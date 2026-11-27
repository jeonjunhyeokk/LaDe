from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd


RAW_VARS = {
    'pm10': 'aq_pm10',
    'pm2_5': 'aq_pm2_5',
    'carbon_monoxide': 'aq_carbon_monoxide',
    'nitrogen_dioxide': 'aq_nitrogen_dioxide',
    'sulphur_dioxide': 'aq_sulphur_dioxide',
    'ozone': 'aq_ozone',
    'us_aqi': 'aq_us_aqi',
    'european_aqi': 'aq_european_aqi',
}


def derive_date_range(demand_input: Path) -> tuple[str, str]:
    df = pd.read_csv(demand_input, usecols=['datetime'])
    dt = pd.to_datetime(df['datetime'])
    return dt.min().strftime('%Y-%m-%d'), dt.max().strftime('%Y-%m-%d')


def fetch_city_air_quality(
    base_url: str,
    city: str,
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
    timezone: str,
) -> pd.DataFrame:
    params = {
        'latitude': latitude,
        'longitude': longitude,
        'start_date': start_date,
        'end_date': end_date,
        'hourly': ','.join(RAW_VARS.keys()),
        'timezone': timezone,
    }
    url = f'{base_url}?{urlencode(params)}'
    with urlopen(url) as response:
        payload = json.loads(response.read().decode('utf-8'))

    hourly = pd.DataFrame(payload['hourly'])
    hourly = hourly.rename(columns=RAW_VARS)
    hourly['datetime'] = pd.to_datetime(hourly['time'])
    hourly = hourly.drop(columns=['time'])
    hourly.insert(0, 'city', city)
    hourly.insert(1, 'latitude', latitude)
    hourly.insert(2, 'longitude', longitude)
    return hourly


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Fetch hourly historical air-quality features for LaDe cities.'
    )
    parser.add_argument('--centroids-input', type=Path, default=Path('archive/city_centroids.csv'))
    parser.add_argument('--demand-input', type=Path, default=Path('archive/demand_pickup_1d_no_aoi.csv'))
    parser.add_argument('--output', type=Path, default=Path('archive/city_air_quality_hourly_raw.csv'))
    parser.add_argument('--start-date', default='')
    parser.add_argument('--end-date', default='')
    parser.add_argument('--timezone', default='Asia/Shanghai')
    parser.add_argument(
        '--base-url',
        default='https://air-quality-api.open-meteo.com/v1/air-quality',
    )
    args = parser.parse_args()

    if args.start_date and args.end_date:
        start_date, end_date = args.start_date, args.end_date
    else:
        start_date, end_date = derive_date_range(args.demand_input)

    centroids = pd.read_csv(args.centroids_input)
    frames = []
    for row in centroids.itertuples(index=False):
        frames.append(
            fetch_city_air_quality(
                args.base_url,
                row.city,
                float(row.latitude),
                float(row.longitude),
                start_date,
                end_date,
                args.timezone,
            )
        )

    out = pd.concat(frames, ignore_index=True)
    out = out[
        [
            'city',
            'latitude',
            'longitude',
            'datetime',
            'aq_pm10',
            'aq_pm2_5',
            'aq_carbon_monoxide',
            'aq_nitrogen_dioxide',
            'aq_sulphur_dioxide',
            'aq_ozone',
            'aq_us_aqi',
            'aq_european_aqi',
        ]
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.output, index=False)
    print(f'Wrote {args.output}')
    print({'start_date': start_date, 'end_date': end_date, 'cities': centroids['city'].tolist()})


if __name__ == '__main__':
    main()
