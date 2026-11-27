from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def bucket_datetime(series: pd.Series, interval: str) -> pd.Series:
    dt = pd.to_datetime(series)
    if interval == '1h':
        return dt.dt.floor('h')
    if interval == '1d':
        return dt.dt.floor('D')
    if interval == '1w':
        return dt.dt.to_period('W').dt.start_time
    raise ValueError(f'Unsupported interval: {interval}')


def main() -> None:
    parser = argparse.ArgumentParser(description='Aggregate an existing demand table to a coarser interval.')
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--interval', choices=['1h', '1d', '1w'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    group_cols = ['city', 'region_id']
    if 'aoi_id' in df.columns:
        group_cols.append('aoi_id')
    df['datetime'] = bucket_datetime(df['datetime'], args.interval)
    out = df.groupby(group_cols + ['datetime'], as_index=False)['order_count'].sum()
    out['datetime'] = pd.to_datetime(out['datetime']).dt.strftime('%Y-%m-%d %H:%M:%S')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.output, index=False)
    print(f'Wrote {args.output}')


if __name__ == '__main__':
    main()
