from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def parse_run_name(path: Path) -> tuple[str, int | None]:
    name = path.parent.name
    if '_' not in name:
        return name, None
    dataset, freq_token = name.rsplit('_', 1)
    if freq_token.endswith('m'):
        try:
            return dataset, int(freq_token[:-1])
        except ValueError:
            return dataset, None
    return dataset, None


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Summarize weather binary future-matrix experiment directories.'
    )
    parser.add_argument('--input-root', type=Path, default=Path('archive/weather_binary_future_matrix'))
    parser.add_argument('--output', type=Path, default=Path('archive/weather_binary_future_matrix/overview.csv'))
    args = parser.parse_args()

    frames = []
    for metrics_path in sorted(args.input_root.glob('*/metrics_summary.csv')):
        dataset, freq_minutes = parse_run_name(metrics_path)
        df = pd.read_csv(metrics_path)
        df.insert(0, 'dataset', dataset)
        df.insert(1, 'freq_minutes', freq_minutes)
        frames.append(df)

    if not frames:
        raise FileNotFoundError(f'No metrics_summary.csv files found under {args.input_root}')

    summary = pd.concat(frames, ignore_index=True)
    baseline = summary[summary['weather_representation'] == 'none'][
        ['dataset', 'freq_minutes', 'model', 'mae_mean', 'wape_mean']
    ].rename(columns={'mae_mean': 'baseline_mae', 'wape_mean': 'baseline_wape'})
    raw = summary[summary['weather_representation'] == 'raw_numeric'][
        ['dataset', 'freq_minutes', 'model', 'mae_mean', 'wape_mean']
    ].rename(columns={'mae_mean': 'raw_mae', 'wape_mean': 'raw_wape'})
    binary = summary[summary['weather_representation'] == 'binary'][
        ['dataset', 'freq_minutes', 'model', 'mae_mean', 'wape_mean']
    ].rename(columns={'mae_mean': 'binary_mae', 'wape_mean': 'binary_wape'})

    overview = binary.merge(raw, on=['dataset', 'freq_minutes', 'model'], how='left')
    overview = overview.merge(baseline, on=['dataset', 'freq_minutes', 'model'], how='left')
    overview['binary_minus_raw_mae'] = overview['binary_mae'] - overview['raw_mae']
    overview['binary_minus_baseline_mae'] = overview['binary_mae'] - overview['baseline_mae']
    overview['binary_minus_raw_wape'] = overview['binary_wape'] - overview['raw_wape']
    overview['binary_minus_baseline_wape'] = overview['binary_wape'] - overview['baseline_wape']
    overview['supports_binary_over_raw_mae'] = overview['binary_minus_raw_mae'] < 0
    overview['supports_binary_over_baseline_mae'] = overview['binary_minus_baseline_mae'] < 0

    args.output.parent.mkdir(parents=True, exist_ok=True)
    overview.sort_values(['dataset', 'freq_minutes', 'model']).to_csv(args.output, index=False)
    print(overview.to_string(index=False))
    print(f'Wrote {args.output}')


if __name__ == '__main__':
    main()
