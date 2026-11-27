from __future__ import annotations

import argparse
import itertools
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from build_weather_features import add_binary_features, add_time_series_weather_features


BASELINE_THRESHOLDS = {
    'heavy_rain_mm': 5.0,
    'hot_c': 30.0,
    'humid_pct': 80.0,
    'windy_kmh': 20.0,
    'cloudy_pct': 80.0,
}

DEFAULT_GRID = {
    'heavy_rain_mm': [3.0, 5.0, 8.0],
    'hot_c': [28.0, 30.0, 32.0],
    'humid_pct': [75.0, 80.0, 85.0],
    'windy_kmh': [15.0, 20.0, 25.0],
    'cloudy_pct': [70.0, 80.0, 90.0],
}


def parse_grid(raw: str | None) -> dict[str, list[float]]:
    if not raw:
        return DEFAULT_GRID
    grid = dict(DEFAULT_GRID)
    for spec in raw.split(';'):
        if not spec.strip():
            continue
        key, values = spec.split('=', 1)
        grid[key.strip().replace('-', '_')] = [
            float(part.strip()) for part in values.split(',') if part.strip()
        ]
    required = set(DEFAULT_GRID)
    unknown = sorted(set(grid) - required)
    if unknown:
        raise ValueError(f'Grid keys must be {sorted(required)}; unknown={unknown}')
    return grid


def threshold_combinations(
    grid: dict[str, list[float]],
    *,
    full_factorial: bool,
) -> list[dict[str, float]]:
    keys = list(DEFAULT_GRID)
    if full_factorial:
        return [dict(zip(keys, values)) for values in itertools.product(*(grid[key] for key in keys))]

    combos = [dict(BASELINE_THRESHOLDS)]
    seen = {tuple(sorted(combos[0].items()))}
    for key in keys:
        for value in grid[key]:
            thresholds = dict(BASELINE_THRESHOLDS)
            thresholds[key] = value
            signature = tuple(sorted(thresholds.items()))
            if signature not in seen:
                seen.add(signature)
                combos.append(thresholds)
    return combos


def build_weather_variant(raw_weather: Path, output: Path, thresholds: dict[str, float]) -> None:
    weather = pd.read_csv(raw_weather)
    weather['datetime'] = pd.to_datetime(weather['datetime'])
    weather = add_binary_features(
        weather,
        heavy_rain_mm=thresholds['heavy_rain_mm'],
        hot_c=thresholds['hot_c'],
        humid_pct=thresholds['humid_pct'],
        windy_kmh=thresholds['windy_kmh'],
        cloudy_pct=thresholds['cloudy_pct'],
    )
    weather = add_time_series_weather_features(weather)
    output.parent.mkdir(parents=True, exist_ok=True)
    weather.to_csv(output, index=False)


def run_one(args: argparse.Namespace, thresholds: dict[str, float], idx: int) -> dict[str, object]:
    run_name = (
        f'h{thresholds["hot_c"]:g}_u{thresholds["humid_pct"]:g}_'
        f'r{thresholds["heavy_rain_mm"]:g}_w{thresholds["windy_kmh"]:g}_'
        f'c{thresholds["cloudy_pct"]:g}'
    ).replace('.', 'p')
    run_dir = args.output_root / f'{idx:03d}_{run_name}'
    weather_path = run_dir / 'city_weather_hourly_features.csv'
    result_dir = run_dir / 'result'
    metrics_path = result_dir / 'metrics_summary.csv'

    row = {
        'run_id': idx,
        'run_name': run_name,
        'output_dir': str(result_dir),
        'weather_input': str(weather_path),
        **thresholds,
    }

    if args.only_summarize:
        return {**row, 'status': 'summarize_only'}

    if args.resume and not args.force and metrics_path.exists():
        print(f'Skipping completed run_id={idx} run_name={run_name}', flush=True)
        return {**row, 'status': 'skipped_existing'}

    if not args.dry_run:
        build_weather_variant(args.raw_weather_input, weather_path, thresholds)
        cmd = [
            args.python_bin,
            'scripts/train_weather_binary_hypothesis.py',
            '--demand-input',
            str(args.demand_input),
            '--weather-input',
            str(weather_path),
            '--output-dir',
            str(result_dir),
            '--freq-minutes',
            str(args.freq_minutes),
            '--lag-minutes',
            args.lag_minutes,
            '--rolling-minutes',
            args.rolling_minutes,
            '--calendar-level',
            args.calendar_level,
            '--models',
            args.models,
            '--seeds',
            args.seeds,
            '--permutation-repeats',
            str(args.permutation_repeats),
            '--group-permutation-repeats',
            str(args.group_permutation_repeats),
            '--train-ratio',
            str(args.train_ratio),
            '--valid-ratio',
            str(args.valid_ratio),
            '--top-n-features',
            str(args.top_n_features),
            '--tabnet-max-epochs',
            str(args.tabnet_max_epochs),
            '--tabnet-patience',
            str(args.tabnet_patience),
            '--tabnet-batch-size',
            str(args.tabnet_batch_size),
            '--tabnet-virtual-batch-size',
            str(args.tabnet_virtual_batch_size),
            '--tabnet-device',
            args.tabnet_device,
        ]
        if args.skip_plots:
            cmd.append('--skip-plots')
        if args.test_start:
            cmd.extend(['--test-start', args.test_start])
        if args.test_end:
            cmd.extend(['--test-end', args.test_end])
        print(f'Running run_id={idx} run_name={run_name}', flush=True)
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError as exc:
            if not args.continue_on_error:
                raise
            print(
                f'ERROR run_id={idx} run_name={run_name} exit_code={exc.returncode}',
                file=sys.stderr,
                flush=True,
            )
            return {**row, 'status': 'failed', 'exit_code': exc.returncode}

    return {**row, 'status': 'dry_run' if args.dry_run else 'completed'}


def summarize_runs(rows: list[dict[str, object]], output_root: Path) -> pd.DataFrame:
    frames = []
    for row in rows:
        metrics_path = Path(str(row['output_dir'])) / 'metrics_summary.csv'
        if not metrics_path.exists():
            continue
        metrics = pd.read_csv(metrics_path)
        for key, value in row.items():
            if key not in metrics.columns:
                metrics.insert(0, key, value)
        frames.append(metrics)
    if not frames:
        return pd.DataFrame(rows)

    combined = pd.concat(frames, ignore_index=True)
    combined.to_csv(output_root / 'threshold_sensitivity_metrics_summary.csv', index=False)

    binary = combined[combined['weather_representation'] == 'binary'].copy()
    raw = combined[combined['weather_representation'] == 'raw_numeric'][
        ['run_id', 'model', 'mae_mean', 'wape_mean']
    ].rename(columns={'mae_mean': 'raw_mae', 'wape_mean': 'raw_wape'})
    overview = binary.merge(raw, on=['run_id', 'model'], how='left')
    overview['binary_minus_raw_mae'] = overview['mae_mean'] - overview['raw_mae']
    overview['binary_minus_raw_wape'] = overview['wape_mean'] - overview['raw_wape']
    overview['supports_binary_over_raw_mae'] = overview['binary_minus_raw_mae'] < 0
    overview['supports_binary_over_raw_wape'] = overview['binary_minus_raw_wape'] < 0
    overview.to_csv(output_root / 'threshold_sensitivity_overview.csv', index=False)

    model_overview = overview.groupby('model', as_index=False).agg(
        runs=('run_id', 'nunique'),
        binary_over_raw_rate=('supports_binary_over_raw_mae', 'mean'),
        mean_delta_mae=('binary_minus_raw_mae', 'mean'),
        median_delta_mae=('binary_minus_raw_mae', 'median'),
        best_delta_mae=('binary_minus_raw_mae', 'min'),
        worst_delta_mae=('binary_minus_raw_mae', 'max'),
        mean_delta_wape=('binary_minus_raw_wape', 'mean'),
    )
    model_overview['binary_over_raw_rate'] *= 100
    model_overview.to_csv(output_root / 'threshold_sensitivity_by_model.csv', index=False)

    threshold_cols = list(DEFAULT_GRID)
    threshold_effects = []
    for col in threshold_cols:
        threshold_effects.append(
            overview.groupby(['model', col], as_index=False).agg(
                runs=('run_id', 'nunique'),
                binary_over_raw_rate=('supports_binary_over_raw_mae', 'mean'),
                mean_delta_mae=('binary_minus_raw_mae', 'mean'),
                median_delta_mae=('binary_minus_raw_mae', 'median'),
                mean_delta_wape=('binary_minus_raw_wape', 'mean'),
            ).assign(threshold_name=col).rename(columns={col: 'threshold_value'})
        )
    if threshold_effects:
        threshold_summary = pd.concat(threshold_effects, ignore_index=True)
        threshold_summary['binary_over_raw_rate'] *= 100
        threshold_summary[
            [
                'threshold_name',
                'threshold_value',
                'model',
                'runs',
                'binary_over_raw_rate',
                'mean_delta_mae',
                'median_delta_mae',
                'mean_delta_wape',
            ]
        ].to_csv(output_root / 'threshold_sensitivity_by_threshold.csv', index=False)
    return overview


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Run sensitivity checks for binary weather feature thresholds.'
    )
    parser.add_argument('--demand-input', type=Path, default=Path('archive/demand_pickup_1d_no_aoi.csv'))
    parser.add_argument('--raw-weather-input', type=Path, default=Path('archive/city_weather_hourly_raw.csv'))
    parser.add_argument('--output-root', type=Path, default=Path('archive/weather_threshold_sensitivity'))
    parser.add_argument('--freq-minutes', type=int, default=1440)
    parser.add_argument('--lag-minutes', default='1440,10080')
    parser.add_argument('--rolling-minutes', default='none')
    parser.add_argument('--calendar-level', choices=['basic', 'official'], default='official')
    parser.add_argument('--models', default='xgboost,random_forest,hist_gradient_boosting')
    parser.add_argument('--seeds', default='42,7,2024')
    parser.add_argument('--train-ratio', type=float, default=0.7)
    parser.add_argument('--valid-ratio', type=float, default=0.15)
    parser.add_argument('--test-start', default=None)
    parser.add_argument('--test-end', default=None)
    parser.add_argument('--permutation-repeats', type=int, default=3)
    parser.add_argument('--group-permutation-repeats', type=int, default=5)
    parser.add_argument('--top-n-features', type=int, default=30)
    parser.add_argument('--skip-plots', action='store_true')
    parser.add_argument('--tabnet-max-epochs', type=int, default=80)
    parser.add_argument('--tabnet-patience', type=int, default=12)
    parser.add_argument('--tabnet-batch-size', type=int, default=1024)
    parser.add_argument('--tabnet-virtual-batch-size', type=int, default=128)
    parser.add_argument('--tabnet-device', default='auto')
    parser.add_argument('--grid', default=None)
    parser.add_argument(
        '--full-factorial',
        action='store_true',
        help='Run every threshold combination. Default is one-factor-at-a-time around baseline.',
    )
    parser.add_argument('--run-id-start', type=int, default=None)
    parser.add_argument('--run-id-end', type=int, default=None)
    parser.add_argument('--max-runs', type=int, default=None)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--only-summarize', action='store_true')
    parser.add_argument('--continue-on-error', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--python-bin', default='python3')
    args = parser.parse_args()

    grid = parse_grid(args.grid)
    all_combos = threshold_combinations(grid, full_factorial=args.full_factorial)
    indexed_combos = list(enumerate(all_combos, start=1))
    if args.run_id_start is not None:
        indexed_combos = [(idx, thresholds) for idx, thresholds in indexed_combos if idx >= args.run_id_start]
    if args.run_id_end is not None:
        indexed_combos = [(idx, thresholds) for idx, thresholds in indexed_combos if idx <= args.run_id_end]
    if args.max_runs is not None:
        indexed_combos = indexed_combos[: args.max_runs]

    args.output_root.mkdir(parents=True, exist_ok=True)
    config = {
        'args': vars(args),
        'grid': grid,
        'total_full_grid_runs': len(all_combos),
        'selected_runs': len(indexed_combos),
    }
    (args.output_root / 'RUN_CONFIG.json').write_text(
        json.dumps(config, indent=2, default=str),
        encoding='utf-8',
    )

    rows = [run_one(args, thresholds, idx) for idx, thresholds in indexed_combos]
    pd.DataFrame(rows).to_csv(args.output_root / 'threshold_grid.csv', index=False)
    (args.output_root / 'threshold_grid.json').write_text(
        json.dumps(rows, indent=2),
        encoding='utf-8',
    )
    pd.DataFrame(rows).to_csv(args.output_root / 'threshold_run_status.csv', index=False)
    overview = summarize_runs(rows, args.output_root)
    if not overview.empty:
        print(overview.to_string(index=False))
    print(f'Wrote threshold sensitivity artifacts under {args.output_root}')


if __name__ == '__main__':
    main()
