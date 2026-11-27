from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from train_xgboost_weather_ablation import (
    BINARY_WEATHER,
    LAG_WEATHER,
    RAW_WEATHER,
    ROLLING_WEATHER,
    WEATHER_GROUPS,
    aggregate_weather_to_freq,
    demand_bucket,
    expand_dense_grid,
    lag_baseline_specs,
    make_model,
    parse_minutes_list,
    parse_models,
    parse_weather_combos,
    regression_metrics,
    split_by_time,
)

from build_air_quality_features import BINARY_AIR_QUALITY, RAW_AIR_QUALITY


LAG_AIR_QUALITY = [f'{col}_lag_24h' for col in RAW_AIR_QUALITY]
ROLLING_AIR_QUALITY = [f'{col}_rollmean_7d' for col in RAW_AIR_QUALITY]
AIR_QUALITY_GROUPS = {
    'raw': RAW_AIR_QUALITY,
    'binary': BINARY_AIR_QUALITY,
    'lag': LAG_AIR_QUALITY,
    'rolling': ROLLING_AIR_QUALITY,
}


PUBLIC_HOLIDAYS_2020 = {
    '2020-01-01': 'new_year',
    '2020-01-24': 'spring_festival',
    '2020-01-25': 'spring_festival',
    '2020-01-26': 'spring_festival',
    '2020-01-27': 'spring_festival',
    '2020-01-28': 'spring_festival',
    '2020-01-29': 'spring_festival',
    '2020-01-30': 'spring_festival',
    '2020-04-04': 'qingming',
    '2020-04-05': 'qingming',
    '2020-04-06': 'qingming',
    '2020-05-01': 'labor_day',
    '2020-05-02': 'labor_day',
    '2020-05-03': 'labor_day',
    '2020-05-04': 'labor_day',
    '2020-05-05': 'labor_day',
    '2020-06-25': 'dragon_boat',
    '2020-06-26': 'dragon_boat',
    '2020-06-27': 'dragon_boat',
    '2020-10-01': 'national_mid_autumn',
    '2020-10-02': 'national_mid_autumn',
    '2020-10-03': 'national_mid_autumn',
    '2020-10-04': 'national_mid_autumn',
    '2020-10-05': 'national_mid_autumn',
    '2020-10-06': 'national_mid_autumn',
    '2020-10-07': 'national_mid_autumn',
    '2020-10-08': 'national_mid_autumn',
}

ADJUSTED_WORKDAYS_2020 = {
    '2020-01-19',
    '2020-02-01',
    '2020-04-26',
    '2020-05-09',
    '2020-06-28',
    '2020-09-27',
    '2020-10-10',
}


def minutes_to_steps(minutes: int, freq_minutes: int) -> int:
    if minutes % freq_minutes != 0:
        raise ValueError(
            f'Feature window {minutes} minutes is not divisible by dataset frequency '
            f'{freq_minutes} minutes.'
        )
    return minutes // freq_minutes


def add_history_features(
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
    return out


def interval_dates(start: pd.Timestamp, freq_minutes: int) -> pd.DatetimeIndex:
    days = max(1, int(np.ceil(freq_minutes / 1440)))
    return pd.date_range(start.normalize(), periods=days, freq='D')


def add_calendar_features(df: pd.DataFrame, freq_minutes: int) -> pd.DataFrame:
    out = df.copy()
    date = out['datetime'].dt.normalize()
    date_str = date.dt.strftime('%Y-%m-%d')
    holiday_dates = pd.to_datetime(list(PUBLIC_HOLIDAYS_2020)).normalize()
    holiday_set = set(PUBLIC_HOLIDAYS_2020)

    out['hour'] = out['datetime'].dt.hour
    out['dayofweek'] = out['datetime'].dt.dayofweek
    out['day'] = out['datetime'].dt.day
    out['month'] = out['datetime'].dt.month
    out['is_weekend'] = (out['dayofweek'] >= 5).astype(int)
    out['is_public_holiday'] = date_str.isin(PUBLIC_HOLIDAYS_2020).astype(int)
    out['is_adjusted_workday'] = date_str.isin(ADJUSTED_WORKDAYS_2020).astype(int)
    out['is_official_nonworkday'] = (
        (out['is_weekend'].eq(1) & out['is_adjusted_workday'].eq(0))
        | out['is_public_holiday'].eq(1)
    ).astype(int)

    bucket_rows = []
    for ts in out['datetime']:
        dates = interval_dates(ts, freq_minutes)
        labels = dates.strftime('%Y-%m-%d')
        public_holiday_count = int(sum(label in holiday_set for label in labels))
        adjusted_workday_count = int(sum(label in ADJUSTED_WORKDAYS_2020 for label in labels))
        weekend_count = int(sum(day.dayofweek >= 5 for day in dates))
        official_nonworkday_count = int(
            sum(
                (day.dayofweek >= 5 and label not in ADJUSTED_WORKDAYS_2020)
                or label in holiday_set
                for day, label in zip(dates, labels)
            )
        )
        bucket_rows.append(
            {
                'public_holiday_count': public_holiday_count,
                'adjusted_workday_count': adjusted_workday_count,
                'weekend_count': weekend_count,
                'official_nonworkday_count': official_nonworkday_count,
                'official_nonworkday_share': official_nonworkday_count / len(dates),
            }
        )
    out = pd.concat([out.reset_index(drop=True), pd.DataFrame(bucket_rows)], axis=1)

    if len(holiday_dates):
        day_delta = (date.to_numpy(dtype='datetime64[D]')[:, None] - holiday_dates.to_numpy(dtype='datetime64[D]')[None, :]).astype('timedelta64[D]').astype(int)
        abs_delta = np.abs(day_delta)
        out['days_to_nearest_holiday'] = abs_delta.min(axis=1)
        out['is_holiday_window_3d'] = (out['days_to_nearest_holiday'] <= 3).astype(int)
        out['is_pre_holiday_3d'] = ((day_delta < 0) & (day_delta >= -3)).any(axis=1).astype(int)
        out['is_post_holiday_3d'] = ((day_delta > 0) & (day_delta <= 3)).any(axis=1).astype(int)
    else:
        out['days_to_nearest_holiday'] = 999
        out['is_holiday_window_3d'] = 0
        out['is_pre_holiday_3d'] = 0
        out['is_post_holiday_3d'] = 0
    return out


def calendar_feature_cols(level: str) -> list[str]:
    if level == 'none':
        return []
    basic = ['hour', 'dayofweek', 'day', 'month', 'is_weekend']
    if level == 'basic':
        return basic
    official = [
        'is_public_holiday',
        'is_adjusted_workday',
        'is_official_nonworkday',
        'public_holiday_count',
        'adjusted_workday_count',
        'weekend_count',
        'official_nonworkday_count',
        'official_nonworkday_share',
        'days_to_nearest_holiday',
        'is_holiday_window_3d',
        'is_pre_holiday_3d',
        'is_post_holiday_3d',
    ]
    if level == 'official':
        return basic + official
    raise ValueError(f'Unsupported calendar level: {level}')


def parse_air_quality_combos(raw: str) -> list[tuple[str, list[str]]]:
    if raw.strip().lower() in {'', 'none', 'null', '-'}:
        return []
    all_combos = {
        'raw': ['raw'],
        'binary': ['binary'],
        'all': ['raw', 'binary', 'lag', 'rolling'],
    }
    selected = []
    unknown = []
    for name in [part.strip() for part in raw.split(',') if part.strip()]:
        if name not in all_combos:
            unknown.append(name)
        else:
            selected.append((name, all_combos[name]))
    if unknown:
        raise ValueError(
            f'Unknown air-quality combo(s): {unknown}. Valid combos: {sorted(all_combos)}'
        )
    return selected


def aggregate_air_quality_to_freq(air_quality: pd.DataFrame, freq_minutes: int) -> pd.DataFrame:
    df = air_quality.copy()
    df['air_quality_bucket'] = demand_bucket(df['datetime'], freq_minutes)
    agg_map = {}
    for col in RAW_AIR_QUALITY + LAG_AIR_QUALITY + ROLLING_AIR_QUALITY:
        if col not in df.columns:
            continue
        agg_map[col] = 'mean'
    for col in BINARY_AIR_QUALITY:
        if col not in df.columns:
            continue
        agg_map[col] = 'mean'
    return df.groupby(['city', 'air_quality_bucket'], as_index=False).agg(agg_map)


def experiment_specs(weather_combos: str, air_quality_combos: str) -> list[dict]:
    specs = [
        {
            'stage': 'T0_history_only',
            'calendar_level': 'none',
            'weather_combo': 'none',
            'weather_groups': [],
            'air_quality_combo': 'none',
            'air_quality_groups': [],
        },
        {
            'stage': 'T1_basic_calendar',
            'calendar_level': 'basic',
            'weather_combo': 'none',
            'weather_groups': [],
            'air_quality_combo': 'none',
            'air_quality_groups': [],
        },
        {
            'stage': 'T1_official_calendar',
            'calendar_level': 'official',
            'weather_combo': 'none',
            'weather_groups': [],
            'air_quality_combo': 'none',
            'air_quality_groups': [],
        },
    ]
    for combo_name, group_names in parse_weather_combos(weather_combos):
        if combo_name == 'none':
            continue
        specs.append(
            {
                'stage': f'T2_basic_calendar_weather_{combo_name}',
                'calendar_level': 'basic',
                'weather_combo': combo_name,
                'weather_groups': group_names,
                'air_quality_combo': 'none',
                'air_quality_groups': [],
            }
        )
        specs.append(
            {
                'stage': f'T2_official_calendar_weather_{combo_name}',
                'calendar_level': 'official',
                'weather_combo': combo_name,
                'weather_groups': group_names,
                'air_quality_combo': 'none',
                'air_quality_groups': [],
            }
        )
    for aq_combo_name, aq_group_names in parse_air_quality_combos(air_quality_combos):
        specs.append(
            {
                'stage': f'T3_basic_calendar_binary_weather_aq_{aq_combo_name}',
                'calendar_level': 'basic',
                'weather_combo': 'binary',
                'weather_groups': ['binary'],
                'air_quality_combo': aq_combo_name,
                'air_quality_groups': aq_group_names,
            }
        )
    return specs


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Run cumulative T0/T1/T2 ablations for history, calendar, and weather features.'
    )
    parser.add_argument('--demand-input', type=Path, required=True)
    parser.add_argument('--weather-input', type=Path, default=Path('archive/city_weather_hourly_features.csv'))
    parser.add_argument(
        '--air-quality-input',
        type=Path,
        default=None,
        help='Optional hourly air-quality feature table for T3 experiments.',
    )
    parser.add_argument('--output-dir', type=Path, default=Path('archive'))
    parser.add_argument('--freq-minutes', type=int, default=1440)
    parser.add_argument('--lag-minutes', default='1440,10080')
    parser.add_argument('--rolling-minutes', default='none')
    parser.add_argument('--run-prefix', default='calendar_weather_ablation')
    parser.add_argument('--weather-combos', default='raw,binary,all')
    parser.add_argument(
        '--air-quality-combos',
        default='none',
        help='Comma-separated T3 air-quality combos: raw,binary,all. Use none to skip T3.',
    )
    parser.add_argument('--models', default='hist_gradient_boosting')
    parser.add_argument('--include-naive-baselines', action='store_true')
    parser.add_argument('--common-sample', action='store_true', default=True)
    parser.add_argument('--train-ratio', type=float, default=0.7)
    parser.add_argument('--valid-ratio', type=float, default=0.15)
    parser.add_argument('--test-start', default=None)
    parser.add_argument('--test-end', default=None)
    args = parser.parse_args()

    lag_minutes = parse_minutes_list(args.lag_minutes) or []
    rolling_minutes = parse_minutes_list(args.rolling_minutes) or []
    model_names = parse_models(args.models)
    specs = experiment_specs(args.weather_combos, args.air_quality_combos)
    if parse_air_quality_combos(args.air_quality_combos) and args.air_quality_input is None:
        raise ValueError('--air-quality-input is required when --air-quality-combos is not none.')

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
    feature_df = add_history_features(dense, args.freq_minutes, lag_minutes, rolling_minutes)
    feature_df = add_calendar_features(feature_df, args.freq_minutes)
    feature_df['weather_bucket'] = demand_bucket(feature_df['datetime'], args.freq_minutes)

    weather = pd.read_csv(args.weather_input)
    weather['datetime'] = pd.to_datetime(weather['datetime'])
    weather_agg = aggregate_weather_to_freq(weather, args.freq_minutes)
    feature_df = feature_df.merge(weather_agg, on=['city', 'weather_bucket'], how='left')
    feature_df = feature_df.drop(columns=['weather_bucket'])
    if args.air_quality_input is not None:
        feature_df['air_quality_bucket'] = demand_bucket(feature_df['datetime'], args.freq_minutes)
        air_quality = pd.read_csv(args.air_quality_input)
        air_quality['datetime'] = pd.to_datetime(air_quality['datetime'])
        air_quality_agg = aggregate_air_quality_to_freq(air_quality, args.freq_minutes)
        feature_df = feature_df.merge(
            air_quality_agg,
            on=['city', 'air_quality_bucket'],
            how='left',
        )
        feature_df = feature_df.drop(columns=['air_quality_bucket'])

    history_cols = [
        c for c in feature_df.columns if c.startswith('lag_') or c.startswith('rolling_mean_')
    ]
    categorical_cols = ['city', 'region_id', 'aoi_id']
    all_calendar_cols = calendar_feature_cols('official')
    all_weather_cols = RAW_WEATHER + BINARY_WEATHER + LAG_WEATHER + ROLLING_WEATHER
    all_air_quality_cols = [
        col
        for col in RAW_AIR_QUALITY + BINARY_AIR_QUALITY + LAG_AIR_QUALITY + ROLLING_AIR_QUALITY
        if col in feature_df.columns
    ]

    required = history_cols + (all_weather_cols if args.common_sample else [])
    if args.common_sample and args.air_quality_input is not None:
        required += all_air_quality_cols
    feature_df = feature_df.dropna(subset=required).reset_index(drop=True)

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []

    for spec in specs:
        calendar_cols = calendar_feature_cols(spec['calendar_level'])
        weather_cols = sum([WEATHER_GROUPS[name] for name in spec['weather_groups']], [])
        air_quality_cols = sum(
            [AIR_QUALITY_GROUPS[name] for name in spec['air_quality_groups']],
            [],
        )
        air_quality_cols = [col for col in air_quality_cols if col in feature_df.columns]
        cols = (
            history_cols
            + calendar_cols
            + categorical_cols
            + weather_cols
            + air_quality_cols
            + ['datetime', 'order_count']
        )
        run_df = feature_df[cols].copy()
        if not args.common_sample and weather_cols:
            run_df = run_df.dropna(subset=weather_cols).reset_index(drop=True)
        if not args.common_sample and air_quality_cols:
            run_df = run_df.dropna(subset=air_quality_cols).reset_index(drop=True)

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
            metrics = regression_metrics(test_df['order_count'], pred)
            row = {
                'stage': spec['stage'],
                'calendar_level': spec['calendar_level'],
                'weather_combo': spec['weather_combo'],
                'weather_groups': spec['weather_groups'],
                'air_quality_combo': spec['air_quality_combo'],
                'air_quality_groups': spec['air_quality_groups'],
                'weather_feature_count': len(weather_cols),
                'air_quality_feature_count': len(air_quality_cols),
                'model': model_name,
                **metrics,
                'train_rows': len(train_df),
                'valid_rows': len(valid_df),
                'test_rows': len(test_df),
                'feature_count': X_train.shape[1],
                'history_feature_count': len(history_cols),
                'calendar_feature_count': len(calendar_cols),
                'freq_minutes': args.freq_minutes,
                'common_sample': bool(args.common_sample),
                'test_start': args.test_start,
                'test_end': args.test_end,
            }
            rows.append(row)

        if args.include_naive_baselines and spec['stage'] == 'T0_history_only':
            for baseline_name, lag_col in lag_baseline_specs(lag_minutes, args.freq_minutes):
                rows.append(
                    {
                        'stage': spec['stage'],
                        'calendar_level': spec['calendar_level'],
                        'weather_combo': spec['weather_combo'],
                        'weather_groups': spec['weather_groups'],
                        'air_quality_combo': spec['air_quality_combo'],
                        'air_quality_groups': spec['air_quality_groups'],
                        'weather_feature_count': 0,
                        'air_quality_feature_count': 0,
                        'model': baseline_name,
                        **regression_metrics(test_df['order_count'], test_df[lag_col]),
                        'train_rows': len(train_df),
                        'valid_rows': len(valid_df),
                        'test_rows': len(test_df),
                        'feature_count': 1,
                        'history_feature_count': len(history_cols),
                        'calendar_feature_count': 0,
                        'freq_minutes': args.freq_minutes,
                        'common_sample': bool(args.common_sample),
                        'test_start': args.test_start,
                        'test_end': args.test_end,
                    }
                )

    summary = pd.DataFrame(rows)
    summary.to_csv(output_dir / f'{args.run_prefix}_summary.csv', index=False)
    with (output_dir / f'{args.run_prefix}_summary.json').open('w', encoding='utf-8') as handle:
        json.dump(rows, handle, indent=2)
    print(summary.sort_values(['model', 'mae', 'rmse']).to_string(index=False))
    print(f'Wrote {output_dir / f"{args.run_prefix}_summary.csv"}')


if __name__ == '__main__':
    main()
