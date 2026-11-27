from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

try:
    import xgboost as xgb
except ModuleNotFoundError:
    xgb = None

RAW_WEATHER = ['temp', 'precip', 'humidity', 'wind', 'cloudcover']
BINARY_WEATHER = ['is_rainy', 'is_heavy_rain', 'is_hot', 'is_humid', 'is_windy', 'is_cloudy']
LAG_WEATHER = (
    [f'{col}_lag_1h' for col in RAW_WEATHER]
    + [f'{col}_lag_3h' for col in RAW_WEATHER]
    + [f'{col}_lag_24h' for col in RAW_WEATHER]
)
ROLLING_WEATHER = [f'{col}_rollmean_7d' for col in RAW_WEATHER]
WEATHER_GROUPS = {
    'raw': RAW_WEATHER,
    'binary': BINARY_WEATHER,
    'lag': LAG_WEATHER,
    'rolling': ROLLING_WEATHER,
}


def positive_only_mape(actual: pd.Series, pred: pd.Series) -> float:
    mask = actual > 0
    if not mask.any():
        return float('nan')
    return float((((actual[mask] - pred[mask]).abs()) / actual[mask]).mean() * 100)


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


def regression_metrics(actual: pd.Series, pred: pd.Series) -> dict[str, float]:
    pred_series = pd.Series(pred, index=actual.index)
    return {
        'mae': float(mean_absolute_error(actual, pred_series)),
        'rmse': float(np.sqrt(mean_squared_error(actual, pred_series))),
        'mape_positive': positive_only_mape(actual, pred_series),
        'wape': wape(actual, pred_series),
        'smape': smape(actual, pred_series),
    }


def parse_minutes_list(raw: str | None):
    if raw is None:
        return None
    normalized = raw.strip().lower()
    if normalized in {'', 'none', 'null', '-'}:
        return []
    return [int(part.strip()) for part in raw.split(',') if part.strip()]


def minutes_to_steps(minutes: int, freq_minutes: int) -> int:
    if minutes % freq_minutes != 0:
        raise ValueError(
            f'Feature window {minutes} minutes is not divisible by dataset frequency '
            f'{freq_minutes} minutes.'
        )
    return minutes // freq_minutes


def demand_bucket(series: pd.Series, freq_minutes: int) -> pd.Series:
    dt = pd.to_datetime(series)
    if freq_minutes < 60:
        return dt.dt.floor('h')
    if freq_minutes < 1440:
        return dt.dt.floor(f'{freq_minutes}min')
    if freq_minutes == 1440:
        return dt.dt.floor('D')
    if freq_minutes == 10080:
        return dt.dt.to_period('W').dt.start_time
    if freq_minutes % 1440 == 0:
        days = freq_minutes // 1440
        return dt.dt.floor(f'{days}D')
    return dt.dt.floor(f'{freq_minutes}min')


def expand_dense_grid(df: pd.DataFrame, freq: str) -> pd.DataFrame:
    group_cols = ['city', 'region_id', 'aoi_id']
    frames = []
    for keys, group in df.groupby(group_cols, dropna=False):
        full_index = pd.date_range(group['datetime'].min(), group['datetime'].max(), freq=freq)
        dense = (
            group.set_index('datetime')
            .reindex(full_index)
            .rename_axis('datetime')
            .reset_index()
        )
        dense['order_count'] = dense['order_count'].fillna(0)
        for col, value in zip(group_cols, keys):
            dense[col] = value
        frames.append(dense[group_cols + ['datetime', 'order_count']])
    return pd.concat(frames, ignore_index=True)


def add_base_history_features(
    df: pd.DataFrame,
    freq_minutes: int,
    lag_minutes: list[int],
    rolling_minutes: list[int],
) -> pd.DataFrame:
    out = df.sort_values(['city', 'region_id', 'aoi_id', 'datetime']).copy()
    group_cols = ['city', 'region_id', 'aoi_id']
    for minutes in lag_minutes:
        step = minutes_to_steps(minutes, freq_minutes)
        out[f'lag_{minutes}m'] = out.groupby(group_cols)['order_count'].shift(step)
    for minutes in rolling_minutes:
        step = minutes_to_steps(minutes, freq_minutes)
        out[f'rolling_mean_{minutes}m'] = out.groupby(group_cols)['order_count'].transform(
            lambda s: s.shift(1).rolling(window=step, min_periods=1).mean()
        )
    out['hour'] = out['datetime'].dt.hour
    out['dayofweek'] = out['datetime'].dt.dayofweek
    out['day'] = out['datetime'].dt.day
    out['month'] = out['datetime'].dt.month
    out['is_weekend'] = (out['dayofweek'] >= 5).astype(int)
    return out


def aggregate_weather_to_freq(weather: pd.DataFrame, freq_minutes: int) -> pd.DataFrame:
    df = weather.copy()
    df['weather_bucket'] = demand_bucket(df['datetime'], freq_minutes)
    agg_map = {}
    for col in RAW_WEATHER:
        agg_map[col] = 'sum' if col == 'precip' else 'mean'
    for col in BINARY_WEATHER + LAG_WEATHER + ROLLING_WEATHER:
        agg_map[col] = 'mean'
    out = df.groupby(['city', 'weather_bucket'], as_index=False).agg(agg_map)
    return out


def split_by_time(
    df: pd.DataFrame,
    train_ratio: float,
    valid_ratio: float,
    test_start: str | None = None,
    test_end: str | None = None,
):
    if test_start:
        start = pd.Timestamp(test_start)
        end = pd.Timestamp(test_end) if test_end else df['datetime'].max()
        train_valid_df = df[df['datetime'] < start]
        test_df = df[(df['datetime'] >= start) & (df['datetime'] <= end)]
        timestamps = sorted(train_valid_df['datetime'].drop_duplicates())
        if not timestamps or test_df.empty:
            raise ValueError('Explicit test window produced empty train/validation or test data.')
        train_end = timestamps[int(len(timestamps) * train_ratio / (train_ratio + valid_ratio))]
        train_df = train_valid_df[train_valid_df['datetime'] < train_end]
        valid_df = train_valid_df[train_valid_df['datetime'] >= train_end]
        return train_df, valid_df, test_df

    timestamps = sorted(df['datetime'].drop_duplicates())
    train_end = timestamps[int(len(timestamps) * train_ratio)]
    valid_end = timestamps[int(len(timestamps) * (train_ratio + valid_ratio))]
    train_df = df[df['datetime'] < train_end]
    valid_df = df[(df['datetime'] >= train_end) & (df['datetime'] < valid_end)]
    test_df = df[df['datetime'] >= valid_end]
    return train_df, valid_df, test_df


def weather_group_combinations():
    groups = ['raw', 'binary', 'lag', 'rolling']
    combos = [('none', [])]
    combos.extend((name, [name]) for name in groups)
    for pair in itertools.combinations(groups, 2):
        combos.append(('+'.join(pair), list(pair)))
    combos.append(('all', groups))
    return combos


def parse_weather_combos(raw: str) -> list[tuple[str, list[str]]]:
    all_combos = dict(weather_group_combinations())
    if raw.strip().lower() in {'', 'all-combos', '*'}:
        return weather_group_combinations()
    selected = []
    unknown = []
    for name in [part.strip() for part in raw.split(',') if part.strip()]:
        if name not in all_combos:
            unknown.append(name)
        else:
            selected.append((name, all_combos[name]))
    if unknown:
        raise ValueError(
            f'Unknown weather combo(s): {unknown}. Valid combos: {sorted(all_combos)}'
        )
    if not selected:
        raise ValueError('At least one weather combo must be selected.')
    return selected


def parse_models(raw: str) -> list[str]:
    models = [part.strip().lower() for part in raw.split(',') if part.strip()]
    if not models:
        raise ValueError('At least one model must be selected.')
    valid = {'xgboost', 'hist_gradient_boosting', 'random_forest'}
    unknown = sorted(set(models) - valid)
    if unknown:
        raise ValueError(f'Unknown model(s): {unknown}. Valid models: {sorted(valid)}')
    return models


def make_model(model_name: str):
    if model_name == 'xgboost':
        if xgb is None:
            raise ModuleNotFoundError(
                'xgboost is required for --models xgboost. '
                'Install dependencies with `pip install -r requirements.txt`.'
            )
        return xgb.XGBRegressor(
            n_estimators=300,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            objective='reg:squarederror',
            random_state=42,
        )
    if model_name == 'hist_gradient_boosting':
        return HistGradientBoostingRegressor(
            max_iter=250,
            learning_rate=0.05,
            max_leaf_nodes=31,
            l2_regularization=0.0,
            random_state=42,
        )
    if model_name == 'random_forest':
        return RandomForestRegressor(
            n_estimators=120,
            max_depth=18,
            min_samples_leaf=2,
            n_jobs=-1,
            random_state=42,
        )
    raise ValueError(f'Unsupported model: {model_name}')


def lag_baseline_specs(lag_minutes: list[int], freq_minutes: int) -> list[tuple[str, str]]:
    candidates = [
        ('naive_previous_slot', freq_minutes),
        ('naive_previous_day', 1440),
        ('naive_previous_week', 10080),
    ]
    specs = []
    for name, minutes in candidates:
        col = f'lag_{minutes}m'
        if minutes in lag_minutes:
            specs.append((name, col))
    return specs


def append_metric_row(
    rows: list[dict],
    *,
    combo_name: str,
    group_names: list[str],
    selected_weather_cols: list[str],
    model_name: str,
    metrics: dict[str, float],
    train_rows: int,
    valid_rows: int,
    test_rows: int,
    feature_count: int,
    freq_minutes: int,
    common_sample: bool,
    test_start: str | None,
    test_end: str | None,
) -> dict:
    row = {
        'combo': combo_name,
        'groups': group_names,
        'weather_feature_count': len(selected_weather_cols),
        'model': model_name,
        **metrics,
        'train_rows': int(train_rows),
        'valid_rows': int(valid_rows),
        'test_rows': int(test_rows),
        'feature_count': int(feature_count),
        'freq_minutes': freq_minutes,
        'common_sample': bool(common_sample),
        'test_start': test_start,
        'test_end': test_end,
    }
    rows.append(row)
    return row


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Run weather-feature ablation on top of the region-level demand baseline.'
    )
    parser.add_argument('--demand-input', type=Path, required=True)
    parser.add_argument(
        '--weather-input',
        type=Path,
        default=Path('archive/city_weather_hourly_features.csv'),
    )
    parser.add_argument('--output-dir', type=Path, default=Path('archive'))
    parser.add_argument('--freq-minutes', type=int, default=30)
    parser.add_argument('--lag-minutes', default='30,60,90,1440,10080')
    parser.add_argument('--rolling-minutes', default='90,1440')
    parser.add_argument('--run-prefix', default='weather_ablation')
    parser.add_argument(
        '--weather-combos',
        default='all-combos',
        help='Comma-separated combos such as none,raw,binary,all. Use all-combos for full ablation.',
    )
    parser.add_argument(
        '--models',
        default='xgboost',
        help='Comma-separated models: xgboost,hist_gradient_boosting,random_forest',
    )
    parser.add_argument(
        '--include-naive-baselines',
        action='store_true',
        help='Add previous-slot/day/week lag baselines to the summary.',
    )
    parser.add_argument('--common-sample', action='store_true', default=True)
    parser.add_argument('--train-ratio', type=float, default=0.7)
    parser.add_argument('--valid-ratio', type=float, default=0.15)
    parser.add_argument(
        '--test-start',
        default=None,
        help='Optional inclusive test start timestamp.',
    )
    parser.add_argument('--test-end', default=None, help='Optional inclusive test end timestamp.')
    args = parser.parse_args()

    lag_minutes = parse_minutes_list(args.lag_minutes) or []
    rolling_minutes = parse_minutes_list(args.rolling_minutes) or []
    model_names = parse_models(args.models)
    selected_combos = parse_weather_combos(args.weather_combos)

    demand = pd.read_csv(args.demand_input)
    if 'aoi_id' not in demand.columns:
        demand['aoi_id'] = 'all'
    demand['datetime'] = pd.to_datetime(demand['datetime'])
    freq_alias = (
        f'{args.freq_minutes}min'
        if args.freq_minutes < 1440
        else ('D' if args.freq_minutes == 1440 else '7D')
    )
    dense = expand_dense_grid(
        demand[['city', 'region_id', 'aoi_id', 'datetime', 'order_count']],
        freq=freq_alias,
    )
    feature_df = add_base_history_features(dense, args.freq_minutes, lag_minutes, rolling_minutes)
    feature_df['weather_bucket'] = demand_bucket(feature_df['datetime'], args.freq_minutes)

    weather = pd.read_csv(args.weather_input)
    weather['datetime'] = pd.to_datetime(weather['datetime'])
    weather_agg = aggregate_weather_to_freq(weather, args.freq_minutes)
    feature_df = feature_df.merge(weather_agg, on=['city', 'weather_bucket'], how='left')
    feature_df = feature_df.drop(columns=['weather_bucket'])

    base_feature_cols = [
        c for c in feature_df.columns if c.startswith('lag_') or c.startswith('rolling_mean_')
    ]
    base_feature_cols += ['hour', 'dayofweek', 'day', 'month', 'is_weekend']
    categorical_cols = ['city', 'region_id', 'aoi_id']
    all_weather_cols = sum(WEATHER_GROUPS.values(), [])

    if args.common_sample:
        feature_df = (
            feature_df.dropna(subset=base_feature_cols + all_weather_cols)
            .reset_index(drop=True)
        )
    else:
        feature_df = feature_df.dropna(subset=base_feature_cols).reset_index(drop=True)

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_rows = []

    for combo_name, group_names in selected_combos:
        selected_weather_cols = sum([WEATHER_GROUPS[name] for name in group_names], [])
        cols = (
            base_feature_cols
            + categorical_cols
            + selected_weather_cols
            + ['datetime', 'order_count']
        )
        run_df = feature_df[cols].copy()
        if not args.common_sample and selected_weather_cols:
            run_df = run_df.dropna(subset=selected_weather_cols).reset_index(drop=True)

        train_df, valid_df, test_df = split_by_time(
            run_df,
            args.train_ratio,
            args.valid_ratio,
            test_start=args.test_start,
            test_end=args.test_end,
        )
        feature_cols = [c for c in run_df.columns if c not in {'datetime', 'order_count'}]

        X_train = pd.get_dummies(train_df[feature_cols], columns=categorical_cols)
        X_valid = pd.get_dummies(valid_df[feature_cols], columns=categorical_cols)
        X_test = pd.get_dummies(test_df[feature_cols], columns=categorical_cols)
        X_valid = X_valid.reindex(columns=X_train.columns, fill_value=0)
        X_test = X_test.reindex(columns=X_train.columns, fill_value=0)

        for model_name in model_names:
            model = make_model(model_name)
            if model_name == 'xgboost':
                model.fit(
                    X_train,
                    train_df['order_count'],
                    eval_set=[(X_valid, valid_df['order_count'])],
                    verbose=False,
                )
            else:
                model.fit(X_train, train_df['order_count'])
            pred = model.predict(X_test)
            metrics = append_metric_row(
                summary_rows,
                combo_name=combo_name,
                group_names=group_names,
                selected_weather_cols=selected_weather_cols,
                model_name=model_name,
                metrics=regression_metrics(test_df['order_count'], pred),
                train_rows=len(train_df),
                valid_rows=len(valid_df),
                test_rows=len(test_df),
                feature_count=X_train.shape[1],
                freq_minutes=args.freq_minutes,
                common_sample=args.common_sample,
                test_start=args.test_start,
                test_end=args.test_end,
            )
            safe_model_name = model_name.replace('_', '-')
            metrics_name = f'{args.run_prefix}_{combo_name}_{safe_model_name}_metrics.json'
            metrics_path = output_dir / metrics_name
            with metrics_path.open('w', encoding='utf-8') as handle:
                json.dump(metrics, handle, indent=2)

        if args.include_naive_baselines and combo_name == 'none':
            for baseline_name, lag_col in lag_baseline_specs(lag_minutes, args.freq_minutes):
                metrics = append_metric_row(
                    summary_rows,
                    combo_name=combo_name,
                    group_names=group_names,
                    selected_weather_cols=selected_weather_cols,
                    model_name=baseline_name,
                    metrics=regression_metrics(test_df['order_count'], test_df[lag_col]),
                    train_rows=len(train_df),
                    valid_rows=len(valid_df),
                    test_rows=len(test_df),
                    feature_count=1,
                    freq_minutes=args.freq_minutes,
                    common_sample=args.common_sample,
                    test_start=args.test_start,
                    test_end=args.test_end,
                )
                metrics_name = f'{args.run_prefix}_{combo_name}_{baseline_name}_metrics.json'
                metrics_path = output_dir / metrics_name
                with metrics_path.open('w', encoding='utf-8') as handle:
                    json.dump(metrics, handle, indent=2)

    summary = (
        pd.DataFrame(summary_rows)
        .sort_values(['model', 'mae', 'rmse'])
        .reset_index(drop=True)
    )
    summary.to_csv(output_dir / f'{args.run_prefix}_summary.csv', index=False)
    with (output_dir / f'{args.run_prefix}_summary.json').open('w', encoding='utf-8') as handle:
        json.dump(summary_rows, handle, indent=2)
    print(summary.to_string(index=False))
    print(f'Wrote {output_dir / f"{args.run_prefix}_summary.csv"}')


if __name__ == '__main__':
    main()
