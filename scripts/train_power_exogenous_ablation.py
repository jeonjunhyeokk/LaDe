from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

try:
    import xgboost as xgb
except ModuleNotFoundError:
    xgb = None


TARGET = '전력수요량(MWh)'
FAST_CHARGE = '급속충전'
SLOW_CHARGE = '완속충전'
TEMP = '기온(°C)'
HUMIDITY = '습도(%)'
GROUND_TEMP = '지면온도(°C)'


def wape(actual: pd.Series, pred: pd.Series) -> float:
    denominator = actual.abs().sum()
    if denominator == 0:
        return float('nan')
    return float((actual - pred).abs().sum() / denominator * 100)


def smape(actual: pd.Series, pred: pd.Series) -> float:
    denominator = actual.abs() + pred.abs()
    mask = denominator > 0
    if not mask.any():
        return float('nan')
    return float((2 * (actual[mask] - pred[mask]).abs() / denominator[mask]).mean() * 100)


def metrics(actual: pd.Series, pred) -> dict[str, float]:
    pred_series = pd.Series(pred, index=actual.index)
    return {
        'mae': float(mean_absolute_error(actual, pred_series)),
        'rmse': float(np.sqrt(mean_squared_error(actual, pred_series))),
        'wape': wape(actual, pred_series),
        'smape': smape(actual, pred_series),
    }


def make_model(name: str):
    if name == 'hist_gradient_boosting':
        return HistGradientBoostingRegressor(
            max_iter=250,
            learning_rate=0.05,
            max_leaf_nodes=31,
            random_state=42,
        )
    if name == 'random_forest':
        return RandomForestRegressor(
            n_estimators=160,
            max_depth=18,
            min_samples_leaf=2,
            n_jobs=-1,
            random_state=42,
        )
    if name == 'xgboost':
        if xgb is None:
            raise ModuleNotFoundError('Install xgboost to use --models xgboost.')
        return xgb.XGBRegressor(
            n_estimators=350,
            max_depth=5,
            learning_rate=0.04,
            subsample=0.9,
            colsample_bytree=0.9,
            objective='reg:squarederror',
            random_state=42,
        )
    raise ValueError(f'Unknown model: {name}')


def parse_models(raw: str) -> list[str]:
    out = [part.strip() for part in raw.split(',') if part.strip()]
    if not out:
        raise ValueError('At least one model is required.')
    return out


def load_hourly(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df['datetime'] = pd.to_datetime(df['날짜'], format='%Y.%m.%d %H:%M')
    df = df.sort_values('datetime').reset_index(drop=True)
    df['is_holiday'] = df['is_holiday'].astype(int)
    df['is_weekend'] = (df['day_type'].astype(str).str.lower() == 'weekend').astype(int)
    df['weather_is_hot'] = (df[TEMP] >= 28).astype(int)
    df['weather_is_cold'] = (df[TEMP] <= 0).astype(int)
    df['weather_is_humid'] = (df[HUMIDITY] >= 80).astype(int)
    df['charge_total'] = df[FAST_CHARGE] + df[SLOW_CHARGE]
    return df


def aggregate(df: pd.DataFrame, interval: str) -> pd.DataFrame:
    if interval == '1h':
        out = df[
            [
                'datetime',
                TARGET,
                FAST_CHARGE,
                SLOW_CHARGE,
                'charge_total',
                TEMP,
                HUMIDITY,
                GROUND_TEMP,
                'weather_is_hot',
                'weather_is_cold',
                'weather_is_humid',
                'is_holiday',
                'is_weekend',
            ]
        ].copy()
        return out

    rule = {'1d': 'D', '1w': '7D'}[interval]
    grouped = df.set_index('datetime').resample(rule, origin='start_day')
    out = grouped.agg(
        {
            TARGET: 'sum',
            FAST_CHARGE: 'sum',
            SLOW_CHARGE: 'sum',
            'charge_total': 'sum',
            TEMP: 'mean',
            HUMIDITY: 'mean',
            GROUND_TEMP: 'mean',
            'weather_is_hot': 'mean',
            'weather_is_cold': 'mean',
            'weather_is_humid': 'mean',
            'is_holiday': 'max',
            'is_weekend': 'mean',
        }
    ).reset_index()
    return out


def add_features(df: pd.DataFrame, interval: str) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    out = df.copy()
    if interval == '1h':
        lag_steps = {'lag_1h': 1, 'lag_24h': 24, 'lag_168h': 168}
        rolling_steps = {'rolling_24h': 24, 'rolling_168h': 168}
    elif interval == '1d':
        lag_steps = {'lag_1d': 1, 'lag_7d': 7}
        rolling_steps = {'rolling_7d': 7}
    else:
        lag_steps = {'lag_1w': 1}
        rolling_steps = {'rolling_4w': 4}

    history_cols = []
    for col, step in lag_steps.items():
        out[col] = out[TARGET].shift(step)
        history_cols.append(col)
    for col, step in rolling_steps.items():
        out[col] = out[TARGET].shift(1).rolling(window=step, min_periods=1).mean()
        history_cols.append(col)

    out['hour'] = out['datetime'].dt.hour
    out['dayofweek'] = out['datetime'].dt.dayofweek
    out['month'] = out['datetime'].dt.month
    out['day'] = out['datetime'].dt.day

    calendar_cols = ['dayofweek', 'month', 'day', 'is_holiday', 'is_weekend']
    if interval == '1h':
        calendar_cols = ['hour'] + calendar_cols

    weather_cols = [
        TEMP,
        HUMIDITY,
        GROUND_TEMP,
        'weather_is_hot',
        'weather_is_cold',
        'weather_is_humid',
    ]
    ev_cols = [FAST_CHARGE, SLOW_CHARGE, 'charge_total']
    groups = {
        'history': history_cols,
        'calendar': calendar_cols,
        'weather': weather_cols,
        'ev': ev_cols,
    }
    return out, groups


def split_time(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    n = len(df)
    train_end = int(n * 0.7)
    valid_end = int(n * 0.85)
    return df.iloc[:train_end], df.iloc[train_end:valid_end], df.iloc[valid_end:]


def run_interval(df: pd.DataFrame, interval: str, models: list[str]) -> list[dict]:
    data = aggregate(df, interval)
    feature_df, groups = add_features(data, interval)
    required_cols = groups['history'] + groups['calendar'] + groups['weather'] + groups['ev']
    feature_df = feature_df.dropna(subset=required_cols + [TARGET]).reset_index(drop=True)

    specs = [
        ('T0_history_only', groups['history']),
        ('T1_calendar', groups['history'] + groups['calendar']),
        ('T2_weather', groups['history'] + groups['calendar'] + groups['weather']),
        ('T3_ev_charging', groups['history'] + groups['calendar'] + groups['weather'] + groups['ev']),
    ]
    rows = []
    for stage, feature_cols in specs:
        train, valid, test = split_time(feature_df)
        X_train = train[feature_cols]
        X_valid = valid[feature_cols]
        X_test = test[feature_cols]
        for model_name in models:
            model = make_model(model_name)
            if model_name == 'xgboost':
                model.fit(X_train, train[TARGET], eval_set=[(X_valid, valid[TARGET])], verbose=False)
            else:
                model.fit(X_train, train[TARGET])
            pred = model.predict(X_test)
            rows.append(
                {
                    'interval': interval,
                    'stage': stage,
                    'model': model_name,
                    **metrics(test[TARGET], pred),
                    'train_rows': len(train),
                    'valid_rows': len(valid),
                    'test_rows': len(test),
                    'feature_count': len(feature_cols),
                }
            )

        if stage == 'T0_history_only':
            for col in groups['history']:
                if col.startswith('lag_'):
                    rows.append(
                        {
                            'interval': interval,
                            'stage': stage,
                            'model': f'naive_{col}',
                            **metrics(test[TARGET], test[col]),
                            'train_rows': len(train),
                            'valid_rows': len(valid),
                            'test_rows': len(test),
                            'feature_count': 1,
                        }
                    )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description='Run exogenous-variable ablation for power demand data.')
    parser.add_argument(
        '--input',
        type=Path,
        default=Path('/Users/jeonjunhyeok/Desktop/Lab/APJCRI 논문/ML/archive/DATA.csv'),
    )
    parser.add_argument('--output-dir', type=Path, default=Path('archive'))
    parser.add_argument('--run-prefix', default='power_exogenous_ablation')
    parser.add_argument('--intervals', default='1h,1d,1w')
    parser.add_argument('--models', default='hist_gradient_boosting,xgboost,random_forest')
    args = parser.parse_args()

    hourly = load_hourly(args.input)
    intervals = [part.strip() for part in args.intervals.split(',') if part.strip()]
    models = parse_models(args.models)
    rows = []
    for interval in intervals:
        rows.extend(run_interval(hourly, interval, models))

    out = pd.DataFrame(rows)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.output_dir / f'{args.run_prefix}_summary.csv', index=False)
    with (args.output_dir / f'{args.run_prefix}_summary.json').open('w', encoding='utf-8') as handle:
        json.dump(rows, handle, ensure_ascii=False, indent=2)
    print(out.sort_values(['interval', 'mae']).to_string(index=False))
    print(f'Wrote {args.output_dir / f"{args.run_prefix}_summary.csv"}')


if __name__ == '__main__':
    main()
