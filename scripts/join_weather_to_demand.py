from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser(description='Join city-level hourly weather features into a demand table.')
    parser.add_argument('--demand-input', type=Path, required=True)
    parser.add_argument('--weather-input', type=Path, default=Path('archive/city_weather_hourly_features.csv'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()

    demand = pd.read_csv(args.demand_input)
    weather = pd.read_csv(args.weather_input)
    demand['datetime'] = pd.to_datetime(demand['datetime'])
    weather['datetime'] = pd.to_datetime(weather['datetime'])
    demand['weather_datetime'] = demand['datetime'].dt.floor('h')
    weather = weather.rename(columns={'datetime': 'weather_datetime'})

    enriched = demand.merge(weather, on=['city', 'weather_datetime'], how='left')
    enriched = enriched.drop(columns=['weather_datetime'])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    enriched.to_csv(args.output, index=False)
    print(f'Wrote {args.output}')


if __name__ == '__main__':
    main()
