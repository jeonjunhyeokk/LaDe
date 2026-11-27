from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

RAW_COLS = ['temp', 'precip', 'humidity', 'wind', 'cloudcover']


def add_binary_features(df: pd.DataFrame, heavy_rain_mm: float, hot_c: float, humid_pct: float, windy_kmh: float, cloudy_pct: float) -> pd.DataFrame:
    out = df.copy()
    out['is_rainy'] = (out['precip'] > 0).astype(int)
    out['is_heavy_rain'] = (out['precip'] >= heavy_rain_mm).astype(int)
    out['is_hot'] = (out['temp'] > hot_c).astype(int)
    out['is_humid'] = (out['humidity'] >= humid_pct).astype(int)
    out['is_windy'] = (out['wind'] >= windy_kmh).astype(int)
    out['is_cloudy'] = (out['cloudcover'] >= cloudy_pct).astype(int)
    return out


def add_time_series_weather_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.sort_values(['city', 'datetime']).copy()
    group = out.groupby('city', group_keys=False)
    for col in RAW_COLS:
        out[f'{col}_lag_1h'] = group[col].shift(1)
        out[f'{col}_lag_3h'] = group[col].shift(3)
        out[f'{col}_lag_24h'] = group[col].shift(24)
        out[f'{col}_rollmean_7d'] = group[col].transform(lambda s: s.shift(1).rolling(window=24 * 7, min_periods=1).mean())
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description='Build binary and time-series weather features from raw hourly weather.')
    parser.add_argument('--input', type=Path, default=Path('archive/city_weather_hourly_raw.csv'))
    parser.add_argument('--output', type=Path, default=Path('archive/city_weather_hourly_features.csv'))
    parser.add_argument('--heavy-rain-mm', type=float, default=5.0)
    parser.add_argument('--hot-c', type=float, default=30.0)
    parser.add_argument('--humid-pct', type=float, default=80.0)
    parser.add_argument('--windy-kmh', type=float, default=20.0)
    parser.add_argument('--cloudy-pct', type=float, default=80.0)
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    df['datetime'] = pd.to_datetime(df['datetime'])
    df = add_binary_features(df, args.heavy_rain_mm, args.hot_c, args.humid_pct, args.windy_kmh, args.cloudy_pct)
    df = add_time_series_weather_features(df)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f'Wrote {args.output}')


if __name__ == '__main__':
    main()
