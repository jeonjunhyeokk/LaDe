from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

import pandas as pd


CITY_MAP = {
    'Chongqing': '重庆',
    'Hangzhou': '杭州',
    'Jilin': '吉林',
    'Shanghai': '上海',
    'Yantai': '烟台',
}

TYPE_MAP = {
    'AQI': 'aq_aqi',
    'PM2.5': 'aq_pm2_5',
    'PM10': 'aq_pm10',
    'SO2': 'aq_sulphur_dioxide',
    'NO2': 'aq_nitrogen_dioxide',
    'O3': 'aq_ozone',
    'CO': 'aq_carbon_monoxide',
}


def fetch_daily_csv(base_url: str, date: pd.Timestamp, timeout: int) -> pd.DataFrame | None:
    date_key = date.strftime('%Y%m%d')
    url = f'{base_url}/china_cities_{date_key}.csv'
    try:
        with urlopen(url, timeout=timeout) as response:
            return pd.read_csv(BytesIO(response.read()))
    except (HTTPError, URLError, TimeoutError) as exc:
        print(f'Skipped {date_key}: {exc}')
        return None


def normalize_daily(df: pd.DataFrame) -> pd.DataFrame:
    required = {'date', 'hour', 'type'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f'Missing required columns: {sorted(missing)}')
    missing_cities = sorted(set(CITY_MAP.values()) - set(df.columns))
    if missing_cities:
        raise ValueError(f'Missing city columns: {missing_cities}')

    subset = df[df['type'].isin(TYPE_MAP)].copy()
    long_df = subset.melt(
        id_vars=['date', 'hour', 'type'],
        value_vars=list(CITY_MAP.values()),
        var_name='city_cn',
        value_name='value',
    )
    reverse_city_map = {value: key for key, value in CITY_MAP.items()}
    long_df['city'] = long_df['city_cn'].map(reverse_city_map)
    long_df['feature'] = long_df['type'].map(TYPE_MAP)
    long_df['datetime'] = pd.to_datetime(
        long_df['date'].astype(str) + long_df['hour'].astype(int).astype(str).str.zfill(2),
        format='%Y%m%d%H',
    )
    wide = (
        long_df.pivot_table(
            index=['city', 'datetime'],
            columns='feature',
            values='value',
            aggfunc='mean',
        )
        .reset_index()
        .rename_axis(columns=None)
    )
    return wide.sort_values(['city', 'datetime']).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Fetch city-level hourly China AQI data from quotsoft.net daily CSV files.'
    )
    parser.add_argument('--start-date', default='2020-05-01')
    parser.add_argument('--end-date', default='2020-10-31')
    parser.add_argument('--output', type=Path, default=Path('archive/city_air_quality_hourly_raw.csv'))
    parser.add_argument('--base-url', default='https://quotsoft.net/air/data')
    parser.add_argument('--timeout', type=int, default=30)
    args = parser.parse_args()

    frames = []
    for date in pd.date_range(args.start_date, args.end_date, freq='D'):
        daily = fetch_daily_csv(args.base_url, date, args.timeout)
        if daily is not None:
            frames.append(normalize_daily(daily))

    if not frames:
        raise RuntimeError('No air-quality files were downloaded.')

    out = pd.concat(frames, ignore_index=True).sort_values(['city', 'datetime'])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.output, index=False)
    print(f'Wrote {args.output}')
    print(
        {
            'start_date': args.start_date,
            'end_date': args.end_date,
            'rows': len(out),
            'cities': sorted(out['city'].unique().tolist()),
        }
    )


if __name__ == '__main__':
    main()
