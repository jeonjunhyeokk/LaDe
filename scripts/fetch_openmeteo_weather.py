from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


RAW_VARS = {
    'temperature_2m': 'temp',
    'precipitation': 'precip',
    'relative_humidity_2m': 'humidity',
    'wind_speed_10m': 'wind',
    'cloud_cover': 'cloudcover',
}


def derive_city_centroids(data_root: Path) -> pd.DataFrame:
    frames = []
    for path in sorted((data_root / 'pickup').glob('*.csv')):
        frames.append(pd.read_csv(path, usecols=['city', 'lng', 'lat']))
    for path in sorted((data_root / 'delivery').glob('*.csv')):
        frames.append(pd.read_csv(path, usecols=['city', 'lng', 'lat']))
    coords = pd.concat(frames, ignore_index=True)
    coords['lng'] = pd.to_numeric(coords['lng'], errors='coerce')
    coords['lat'] = pd.to_numeric(coords['lat'], errors='coerce')
    coords = coords.dropna(subset=['city', 'lng', 'lat'])
    centroids = coords.groupby('city', as_index=False).agg(longitude=('lng', 'median'), latitude=('lat', 'median'))
    return centroids.sort_values('city').reset_index(drop=True)


def derive_date_range(demand_input: Path) -> tuple[str, str]:
    df = pd.read_csv(demand_input, usecols=['datetime'])
    dt = pd.to_datetime(df['datetime'])
    return dt.min().strftime('%Y-%m-%d'), dt.max().strftime('%Y-%m-%d')


def fetch_city_weather(base_url: str, city: str, latitude: float, longitude: float, start_date: str, end_date: str, timezone: str) -> pd.DataFrame:
    params = {
        'latitude': latitude,
        'longitude': longitude,
        'start_date': start_date,
        'end_date': end_date,
        'hourly': ','.join(RAW_VARS.keys()),
        'temperature_unit': 'celsius',
        'wind_speed_unit': 'kmh',
        'precipitation_unit': 'mm',
        'timezone': timezone,
    }
    url = f"{base_url}?{urlencode(params)}"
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
    parser = argparse.ArgumentParser(description='Fetch hourly historical weather for LaDe cities from Open-Meteo.')
    parser.add_argument('--data-root', type=Path, default=Path('.'))
    parser.add_argument('--demand-input', type=Path, default=Path('archive/demand_pickup_30min_no_aoi.csv'))
    parser.add_argument('--output', type=Path, default=Path('archive/city_weather_hourly_raw.csv'))
    parser.add_argument('--centroid-output', type=Path, default=Path('archive/city_centroids.csv'))
    parser.add_argument('--start-date', default='')
    parser.add_argument('--end-date', default='')
    parser.add_argument('--timezone', default='Asia/Shanghai')
    parser.add_argument('--base-url', default='https://archive-api.open-meteo.com/v1/archive')
    args = parser.parse_args()

    if args.start_date and args.end_date:
        start_date, end_date = args.start_date, args.end_date
    else:
        start_date, end_date = derive_date_range(args.demand_input)

    centroids = derive_city_centroids(args.data_root.resolve())
    args.centroid_output.parent.mkdir(parents=True, exist_ok=True)
    centroids.to_csv(args.centroid_output, index=False)

    frames = []
    for row in centroids.itertuples(index=False):
        frames.append(fetch_city_weather(args.base_url, row.city, float(row.latitude), float(row.longitude), start_date, end_date, args.timezone))
    weather = pd.concat(frames, ignore_index=True)
    weather = weather[['city', 'latitude', 'longitude', 'datetime', 'temp', 'precip', 'humidity', 'wind', 'cloudcover']]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    weather.to_csv(args.output, index=False)
    print(f'Wrote {args.output}')
    print(f'Wrote {args.centroid_output}')
    print({'start_date': start_date, 'end_date': end_date, 'cities': centroids['city'].tolist()})


if __name__ == '__main__':
    main()
