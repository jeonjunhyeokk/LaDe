from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


RAW_AIR_QUALITY = [
    'aq_aqi',
    'aq_pm10',
    'aq_pm2_5',
    'aq_carbon_monoxide',
    'aq_nitrogen_dioxide',
    'aq_sulphur_dioxide',
    'aq_ozone',
    'aq_us_aqi',
    'aq_european_aqi',
]
BINARY_AIR_QUALITY = [
    'aq_is_poor_aqi',
    'aq_is_high_pm10',
    'aq_is_high_pm2_5',
    'aq_is_high_ozone',
    'aq_is_poor_us_aqi',
    'aq_is_poor_european_aqi',
]


def add_binary_features(
    df: pd.DataFrame,
    pm10_threshold: float,
    pm25_threshold: float,
    ozone_threshold: float,
    us_aqi_threshold: float,
    european_aqi_threshold: float,
) -> pd.DataFrame:
    out = df.copy()
    if 'aq_aqi' in out:
        out['aq_is_poor_aqi'] = (out['aq_aqi'] >= us_aqi_threshold).astype(int)
    if 'aq_pm10' in out:
        out['aq_is_high_pm10'] = (out['aq_pm10'] >= pm10_threshold).astype(int)
    if 'aq_pm2_5' in out:
        out['aq_is_high_pm2_5'] = (out['aq_pm2_5'] >= pm25_threshold).astype(int)
    if 'aq_ozone' in out:
        out['aq_is_high_ozone'] = (out['aq_ozone'] >= ozone_threshold).astype(int)
    if 'aq_us_aqi' in out:
        out['aq_is_poor_us_aqi'] = (out['aq_us_aqi'] >= us_aqi_threshold).astype(int)
    if 'aq_european_aqi' in out:
        out['aq_is_poor_european_aqi'] = (
            out['aq_european_aqi'] >= european_aqi_threshold
        ).astype(int)
    return out


def add_time_series_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.sort_values(['city', 'datetime']).copy()
    group = out.groupby('city', group_keys=False)
    for col in [col for col in RAW_AIR_QUALITY if col in out.columns]:
        out[f'{col}_lag_24h'] = group[col].shift(24)
        out[f'{col}_rollmean_7d'] = group[col].transform(
            lambda s: s.shift(1).rolling(window=24 * 7, min_periods=1).mean()
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description='Build air-quality feature groups.')
    parser.add_argument('--input', type=Path, default=Path('archive/city_air_quality_hourly_raw.csv'))
    parser.add_argument(
        '--output',
        type=Path,
        default=Path('archive/city_air_quality_hourly_features.csv'),
    )
    parser.add_argument('--pm10-threshold', type=float, default=50.0)
    parser.add_argument('--pm25-threshold', type=float, default=35.0)
    parser.add_argument('--ozone-threshold', type=float, default=100.0)
    parser.add_argument('--us-aqi-threshold', type=float, default=100.0)
    parser.add_argument('--european-aqi-threshold', type=float, default=50.0)
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    df['datetime'] = pd.to_datetime(df['datetime'])
    df = add_binary_features(
        df,
        args.pm10_threshold,
        args.pm25_threshold,
        args.ozone_threshold,
        args.us_aqi_threshold,
        args.european_aqi_threshold,
    )
    df = add_time_series_features(df)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f'Wrote {args.output}')


if __name__ == '__main__':
    main()
