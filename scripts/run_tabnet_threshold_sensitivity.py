"""Daily TabNet threshold grid for Table 5, using the seedfix training helpers."""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.metadata
import json
import os
import platform
import time
from pathlib import Path

import numpy as np
import pandas as pd

from run_weather_threshold_sensitivity import (
    BASELINE_THRESHOLDS, DEFAULT_GRID, build_weather_variant, threshold_combinations,
)
from train_weather_binary_hypothesis import (
    encode_split, extended_metrics, fit_predict, prepare_data, split_by_time, torch,
)

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ('pickup', 'delivery')
SEEDS = [42, 7, 2024]
GRID = dict(enumerate(threshold_combinations(DEFAULT_GRID, full_factorial=True), 1))
BASELINE_ID = next(i for i, thresholds in GRID.items() if thresholds == BASELINE_THRESHOLDS)
SOURCES = [
    'run_tabnet_threshold_sensitivity.py', 'run_weather_threshold_sensitivity.py',
    'train_weather_binary_hypothesis.py', 'train_calendar_weather_ablation.py',
    'train_xgboost_weather_ablation.py', 'build_weather_features.py', 'build_air_quality_features.py',
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')
    temporary.replace(path)


def guard_config(path: Path, config: dict) -> None:
    if path.exists():
        if json.loads(path.read_text()) != config:
            raise ValueError(f'Configuration/data/code/environment changed: {path}. Use a new output root.')
    else:
        if any(path.parent.glob('*/raw/seed_*.json')):
            raise ValueError('Existing results have no RUN_CONFIG.json; refusing to reuse them.')
        write_json(path, config)


def make_config(args: argparse.Namespace) -> dict:
    inputs = ['archive/city_weather_hourly_raw.csv'] + [
        f'archive/demand_{target}_1d_no_aoi.csv' for target in TARGETS
    ]
    references = ['archive/reference_revision_20260909/threshold_summary.csv'] + [
        f'archive/tabnet_main_comparison_seedfix/{target}_1440m/metrics_by_run.csv'
        for target in TARGETS
    ]
    return {
        'schema': 1, 'mode': 'smoke' if args.smoke else 'paper',
        'seeds': [42] if args.smoke else SEEDS,
        'grid': DEFAULT_GRID, 'baseline_thresholds': BASELINE_THRESHOLDS,
        'run_ids': [BASELINE_ID] if args.smoke else list(GRID),
        'training': {
            'freq_minutes': 1440, 'lag_minutes': '1440,10080', 'rolling_minutes': 'none',
            'calendar_level': 'official', 'train_ratio': 0.7, 'valid_ratio': 0.15,
            'test_start': None, 'test_end': None,
            'tabnet_max_epochs': 2 if args.smoke else 150,
            'tabnet_patience': 1 if args.smoke else 25,
            'tabnet_batch_size': 2048, 'tabnet_virtual_batch_size': 256,
            'tabnet_device': args.device,
        },
        'input_sha256': {p: sha256(ROOT / p) for p in inputs},
        'source_sha256': {p: sha256(ROOT / 'scripts' / p) for p in SOURCES},
        'reference_sha256': {p: sha256(ROOT / p) for p in references},
        'environment': {
            'python': platform.python_version(), 'system': platform.system(),
            'machine': platform.machine(), 'host': platform.node(),
            'threads': args.threads,
            'packages': {p: importlib.metadata.version(p) for p in (
                'numpy', 'pandas', 'scikit-learn', 'torch', 'pytorch-tabnet', 'matplotlib',
            )},
            'cuda': torch.version.cuda if torch is not None else None,
            'gpu': torch.cuda.get_device_name(0) if args.device == 'cuda' and torch is not None else None,
        },
    }


def result_path(directory: Path, run_id: int, seed: int) -> Path:
    folder = directory / 'raw' if run_id == 0 else directory / 'grid' / f'{run_id:03d}'
    return folder / f'seed_{seed}.json'


def read_result(directory: Path, target: str, run_id: int, seed: int) -> dict | None:
    path = result_path(directory, run_id, seed)
    if not path.exists():
        return None
    row = json.loads(path.read_text())
    expected = {
        'target': target, 'model': 'tabnet', 'run_id': run_id, 'seed': seed,
        'weather_representation': 'raw_numeric' if run_id == 0 else 'binary',
        'thresholds': None if run_id == 0 else GRID[run_id],
    }
    if any(row.get(key) != value for key, value in expected.items()):
        raise ValueError(f'Invalid result identity: {path}')
    if not all(np.isfinite(row[key]) for key in ('mae', 'wape')):
        raise ValueError(f'Nonfinite metrics: {path}')
    return row


def train_representation(prepared, training, directory, target, run_id, seeds) -> None:
    pending = [seed for seed in seeds if read_result(directory, target, run_id, seed) is None]
    if not pending:
        return
    weather_cols = prepared.raw_weather_cols if run_id == 0 else prepared.binary_weather_cols
    features = prepared.history_cols + prepared.calendar_cols + prepared.categorical_cols + weather_cols
    train, valid, test = split_by_time(
        prepared.feature_df[features + ['datetime', 'order_count']].copy(),
        training.train_ratio, training.valid_ratio,
        test_start=training.test_start, test_end=training.test_end,
    )
    if any(part.empty for part in (train, valid, test)):
        raise ValueError('Empty data split')
    X_train, X_valid, X_test = encode_split(train, valid, test, features, prepared.categorical_cols)
    for seed in pending:
        print(f'Fitting {target} run={run_id:03d} seed={seed} '
              f'representation={"raw_numeric" if run_id == 0 else "binary"}', flush=True)
        start = time.monotonic()
        model, pred, _, _, _ = fit_predict(
            'tabnet', seed, X_train, train['order_count'], X_valid, valid['order_count'], X_test, training,
        )
        row = {
            'target': target, 'model': 'tabnet', 'run_id': run_id, 'seed': seed,
            'weather_representation': 'raw_numeric' if run_id == 0 else 'binary',
            'thresholds': None if run_id == 0 else GRID[run_id],
            **extended_metrics(test['order_count'], pred, train['order_count']),
            'train_rows': len(train), 'valid_rows': len(valid), 'test_rows': len(test),
            'feature_count': X_train.shape[1], 'best_epoch': int(model.best_epoch),
            'elapsed_seconds': time.monotonic() - start,
        }
        write_json(result_path(directory, run_id, seed), row)
        print(f'  MAE={row["mae"]:.6f}, seconds={row["elapsed_seconds"]:.1f}', flush=True)
        del model


def run_target(output: Path, target: str, config: dict, baseline_only: bool) -> None:
    directory = output / f'{target}_1440m'
    directory.mkdir(parents=True, exist_ok=True)
    training = argparse.Namespace(
        **config['training'], demand_input=ROOT / f'archive/demand_{target}_1d_no_aoi.csv',
        weather_input=directory / 'current_weather_features.csv',
    )
    build_weather_variant(ROOT / 'archive/city_weather_hourly_raw.csv', training.weather_input, BASELINE_THRESHOLDS)
    baseline = prepare_data(training)
    # Raw fits can be reused only when the ordered sample and every non-binary input stay identical.
    invariant_cols = [c for c in baseline.feature_df if c not in baseline.binary_weather_cols]
    invariant = baseline.feature_df[invariant_cols]
    parts = split_by_time(baseline.feature_df, training.train_ratio, training.valid_ratio)
    write_json(directory / 'DATASET_CHECK.json', {
        'rows_after_common_sample': len(baseline.feature_df),
        'invariant_sha256': hashlib.sha256(pd.util.hash_pandas_object(invariant, index=True).values.tobytes()).hexdigest(),
        'splits': {name: {'rows': len(part), 'start': str(part.datetime.min()), 'end': str(part.datetime.max())}
                   for name, part in zip(('train', 'valid', 'test'), parts)},
    })
    train_representation(baseline, training, directory, target, 0, config['seeds'])
    ids = [BASELINE_ID] if baseline_only else [BASELINE_ID] + [i for i in config['run_ids'] if i != BASELINE_ID]
    for run_id in ids:
        if all(read_result(directory, target, run_id, s) is not None for s in config['seeds']):
            continue
        if run_id == BASELINE_ID:
            prepared = baseline
        else:
            build_weather_variant(ROOT / 'archive/city_weather_hourly_raw.csv', training.weather_input, GRID[run_id])
            prepared = prepare_data(training)
        pd.testing.assert_frame_equal(invariant, prepared.feature_df[invariant_cols], check_exact=True)
        train_representation(prepared, training, directory, target, run_id, config['seeds'])
        if run_id == BASELINE_ID or run_id % 10 == 0:
            summarize(output, config)


def aggregate_pairs(pairs: pd.DataFrame, seeds: list[int]) -> pd.DataFrame:
    if pairs.empty:
        return pd.DataFrame()
    if pairs.duplicated(['target', 'run_id', 'seed']).any() or not set(pairs.seed).issubset(seeds):
        raise ValueError('Duplicate or unexpected seed in paired results')
    complete = pairs.groupby(['target', 'run_id']).filter(lambda g: set(g.seed) == set(seeds))
    if complete.empty:
        return pd.DataFrame()
    return complete.groupby(['target', 'run_id'], as_index=False).agg(
        seeds=('seed', 'count'), binary_mae_mean=('binary_mae', 'mean'), binary_mae_sd=('binary_mae', 'std'),
        raw_mae_mean=('raw_mae', 'mean'), raw_mae_sd=('raw_mae', 'std'),
        delta_mae_mean=('delta_mae', 'mean'), delta_mae_sd=('delta_mae', 'std'),
        delta_wape_mean=('delta_wape', 'mean'),
    )


def table_rows(combinations: pd.DataFrame) -> pd.DataFrame:
    return combinations.groupby('target', as_index=False).agg(
        runs=('run_id', 'count'), negative_rate=('delta_mae_mean', lambda x: (x < 0).mean()),
        mean_delta=('delta_mae_mean', 'mean'), median_delta=('delta_mae_mean', 'median'),
        best_delta=('delta_mae_mean', 'min'), worst_delta=('delta_mae_mean', 'max'),
    ).assign(model='tabnet')


def summarize(output: Path, config: dict) -> None:
    summary = output / 'summary'
    summary.mkdir(exist_ok=True)
    for name in ('table5_tabnet.csv', 'table5_all_models.csv', 'table5_all_models.md'):
        (summary / name).unlink(missing_ok=True)
    pairs, records, status = [], [], {}
    for target in TARGETS:
        directory = output / f'{target}_1440m'
        raw = {s: read_result(directory, target, 0, s) for s in config['seeds']}
        records.extend(row for row in raw.values() if row is not None)
        completed = binary_fits = 0
        for run_id in config['run_ids']:
            count = 0
            for seed in config['seeds']:
                binary = read_result(directory, target, run_id, seed)
                if binary is None:
                    continue
                binary_fits += 1
                records.append(binary)
                if raw[seed] is None:
                    continue
                for key in ('train_rows', 'valid_rows', 'test_rows'):
                    if raw[seed][key] != binary[key]:
                        raise ValueError(f'Split mismatch: {target}, run={run_id}, seed={seed}')
                count += 1
                pairs.append({
                    'target': target, 'run_id': run_id, 'seed': seed, **GRID[run_id],
                    'binary_mae': binary['mae'], 'raw_mae': raw[seed]['mae'],
                    'delta_mae': binary['mae'] - raw[seed]['mae'],
                    'delta_wape': binary['wape'] - raw[seed]['wape'],
                })
            completed += count == len(config['seeds'])
        status[target] = {
            'raw_fits': sum(row is not None for row in raw.values()), 'binary_fits': binary_fits,
            'complete_combinations': completed, 'expected_combinations': len(config['run_ids']),
            'complete': completed == len(config['run_ids']),
        }
    write_json(summary / 'STATUS.json', {'mode': config['mode'], 'targets': status})
    pair_df = pd.DataFrame(pairs)
    pair_df.to_csv(summary / 'paired_by_seed.csv', index=False)
    combinations = aggregate_pairs(pair_df, config['seeds'])
    combinations.to_csv(summary / 'combinations.csv', index=False)
    if not pair_df.empty:
        pair_df.groupby(['target', 'seed'], as_index=False).agg(
            combinations=('run_id', 'count'), negative_rate=('delta_mae', lambda x: (x < 0).mean()),
            mean_delta=('delta_mae', 'mean'), min_delta=('delta_mae', 'min'), max_delta=('delta_mae', 'max'),
        ).to_csv(summary / 'seed_summary.csv', index=False)
    if records:
        metrics = pd.DataFrame(records).drop(columns='thresholds')
        metrics.to_csv(summary / 'metrics_by_run.csv', index=False)
        reference_rows = []
        for target in TARGETS:
            old = pd.read_csv(ROOT / f'archive/tabnet_main_comparison_seedfix/{target}_1440m/metrics_by_run.csv')
            current = metrics[(metrics.target == target) & metrics.run_id.isin([0, BASELINE_ID])]
            matched = current.merge(old, on=['seed', 'model', 'weather_representation'], suffixes=('_new', '_seedfix'), validate='one_to_one')
            for _, row in matched.iterrows():
                reference_rows.append({
                    'target': target, 'seed': row.seed, 'weather_representation': row.weather_representation,
                    'mae_new': row.mae_new, 'mae_seedfix': row.mae_seedfix,
                    'mae_difference': row.mae_new - row.mae_seedfix,
                })
        pd.DataFrame(reference_rows).to_csv(summary / 'seedfix_comparison.csv', index=False)
    if config['mode'] == 'paper' and all(s['complete'] for s in status.values()):
        tabnet = table_rows(combinations)
        tabnet.to_csv(summary / 'table5_tabnet.csv', index=False)
        trees = pd.read_csv(ROOT / 'archive/reference_revision_20260909/threshold_summary.csv')
        combined = pd.concat([trees, tabnet], ignore_index=True)
        combined['target'] = pd.Categorical(combined.target, TARGETS, ordered=True)
        combined['model'] = pd.Categorical(combined.model, ['hist_gradient_boosting', 'xgboost', 'tabnet'], ordered=True)
        combined = combined.sort_values(['target', 'model'])
        combined.to_csv(summary / 'table5_all_models.csv', index=False)
        labels = {'hist_gradient_boosting': 'HGB', 'xgboost': 'XGBoost', 'tabnet': 'TabNet'}
        lines = ['| Target | Model | Combinations | Binary over raw (%) | Mean ΔMAE | Median ΔMAE | Min ΔMAE | Max ΔMAE |',
                 '|---|---|---:|---:|---:|---:|---:|---:|']
        for row in combined.itertuples():
            lines.append(f'| {row.target.capitalize()} 1 day | {labels[row.model]} | {row.runs} | '
                         f'{row.negative_rate * 100:.1f} | {row.mean_delta:.3f} | {row.median_delta:.3f} | '
                         f'{row.best_delta:.3f} | {row.worst_delta:.3f} |')
        lines += ['', 'ΔMAE = binary − raw, averaged over seeds 42, 7, and 2024 within each combination.',
                  'The percentage counts combinations with a strictly negative mean ΔMAE; it is not a significance probability.',
                  'HGB/XGBoost rows are copied from reference_revision_20260909/threshold_summary.csv.']
        (summary / 'table5_all_models.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'Summary: {status}', flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path)
    parser.add_argument('--target', choices=['all', *TARGETS], default='all')
    parser.add_argument('--device', choices=['cpu', 'cuda'], default='cpu')
    parser.add_argument('--threads', type=int, default=4)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--smoke', action='store_true', help='Isolated two-epoch / one-seed / default-threshold check.')
    mode.add_argument('--baseline-only', action='store_true', help='Full settings at default thresholds; full run resumes these fits.')
    parser.add_argument('--only-summarize', action='store_true')
    args = parser.parse_args()
    if args.threads < 1:
        parser.error('--threads must be positive')
    os.environ['TABNET_NUM_THREADS'] = str(args.threads)
    output = args.output_root or ROOT / ('archive/tabnet_threshold_seedfix_20261111' + ('_smoke' if args.smoke else ''))
    output.mkdir(parents=True, exist_ok=True)
    # One writer per output root prevents concurrent runs from corrupting checkpoints or summaries.
    with (output / '.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error(f'Another process is using {output}')
        config_path = output / 'RUN_CONFIG.json'
        if args.only_summarize:
            summarize(output, json.loads(config_path.read_text()))
            return
        if torch is None or (args.device == 'cuda' and not torch.cuda.is_available()):
            parser.error('Requested torch / TabNet device is unavailable')
        config = make_config(args)
        guard_config(config_path, config)
        pd.DataFrame([{'run_id': i, **GRID[i]} for i in config['run_ids']]).to_csv(output / 'threshold_grid.csv', index=False)
        targets = TARGETS if args.target == 'all' else [args.target]
        try:
            for target in targets:
                run_target(output, target, config, args.baseline_only)
        finally:
            summarize(output, config)


if __name__ == '__main__':
    main()
