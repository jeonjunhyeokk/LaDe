"""Assemble a provenance-aware replacement for the paper's daily results."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path('archive/reference_revision_20260909')


def main():
    records = [json.loads(p.read_text()) for p in (ROOT / 'fits').glob('*.json')]
    base = pd.DataFrame([{k: v for k, v in r.items() if k != 'group_importance'}
                         for r in records if not r['thresholds']])
    assert len(base) == 48
    base.to_csv(ROOT / 'daily_metrics_by_run.csv', index=False)
    daily = base.groupby(['target', 'model', 'representation']).agg(
        mae_mean=('mae', 'mean'), mae_std=('mae', 'std'), wape_mean=('wape', 'mean'),
        rmse_mean=('rmse', 'mean'), r2_mean=('r2', 'mean'), bias_mean=('bias', 'mean')
    ).reset_index()
    daily.to_csv(ROOT / 'daily_metrics_summary.csv', index=False)
    checks = []
    for target in ['pickup', 'delivery']:
        old = pd.read_csv(f'archive/weather_binary_future_matrix_fast/{target}_1440m/'
                          'metrics_by_run.csv').rename(columns={
                              'weather_representation': 'representation'})
        joined = base[base.target == target].merge(old, on=['model', 'seed', 'representation'])
        error = float((joined.mae_x - joined.mae_y).abs().max())
        assert error < 1e-8, (target, error)
        checks.append(dict(check='daily_vs_original_main', target=target,
                           max_absolute_mae_difference=error))

    groups = []
    for r in records:
        for g in r.get('group_importance', []):
            groups.append(dict(target=r['target'], model=r['model'], seed=r['seed'], **g))
    groups = pd.DataFrame(groups)
    groups.to_csv(ROOT / 'joint_group_importance_by_seed.csv', index=False)
    group_summary = groups.groupby(['target', 'model', 'group']).agg(
        importance_mean=('importance', 'mean'), seed_sd=('importance', 'std'),
        permutation_sd_mean=('permutation_sd', 'mean')
    ).reset_index()
    group_summary.to_csv(ROOT / 'joint_group_importance_summary.csv', index=False)

    rows = []
    keys = ['heavy_rain_mm', 'hot_c', 'humid_pct', 'windy_kmh', 'cloudy_pct']
    for target in ['pickup', 'delivery']:
        old_root = Path(f'archive/weather_threshold_sensitivity_full_factorial/{target}_1440m')
        old = pd.read_csv(old_root / 'threshold_sensitivity_overview.csv')
        old_hgb = old[old.model == 'hist_gradient_boosting'].copy()
        fresh = [r for r in records if r['target'] == target and r['thresholds']]
        for r in fresh:
            if r['model'] != 'hist_gradient_boosting':
                continue
            selected = old_hgb.copy()
            for name, val in zip(keys, r['thresholds']):
                selected = selected[np.isclose(selected[name], val)]
            assert len(selected) == 1
            run = selected.iloc[0]
            # The known missing-seed run is replaced, not treated as a replication.
            if not (target == 'pickup' and int(run.run_id) == 1):
                prior = pd.read_csv(Path(run.output_dir) / 'metrics_by_run.csv')
                previous = prior[(prior.model == r['model']) & (prior.seed == r['seed'])
                                 & (prior.weather_representation == 'binary')].iloc[0]
                error = abs(float(previous.mae) - r['mae'])
                assert error < 1e-8, (target, run.run_id, r['seed'], error)
                checks.append(dict(check='hgb_probe_replication', target=target,
                                   run_id=int(run.run_id), seed=r['seed'],
                                   absolute_mae_difference=error))
        for _, old_row in old_hgb.iterrows():
            thresholds = tuple(float(old_row[k]) for k in keys)
            replacement = [r for r in fresh if r['model'] == 'hist_gradient_boosting'
                           and tuple(r['thresholds']) == thresholds]
            if replacement:
                assert {r['seed'] for r in replacement} == {42, 7, 2024}
                mae = np.mean([r['mae'] for r in replacement])
                provenance = 'rerun_20260909'
            else:
                mae = old_row.mae_mean
                provenance = 'retained_hgb_three_seed_result'
            raw = daily[(daily.target == target) & (daily.model == 'hist_gradient_boosting')
                        & (daily.representation == 'raw_numeric')].mae_mean.iloc[0]
            rows.append(dict(target=target, model='hist_gradient_boosting',
                             **dict(zip(keys, thresholds)), binary_mae=mae, raw_mae=raw,
                             delta_mae=mae-raw, provenance=provenance, seed_count=3))
        xgb = pd.DataFrame([r for r in fresh if r['model'] == 'xgboost'])
        assert len(xgb) == 729, (target, len(xgb))
        xgb['threshold_key'] = xgb.thresholds.map(tuple)
        for thresholds, part in xgb.groupby('threshold_key'):
            assert set(part.seed) == {42, 7, 2024}
            raw = daily[(daily.target == target) & (daily.model == 'xgboost')
                        & (daily.representation == 'raw_numeric')].mae_mean.iloc[0]
            mae = part.mae.mean()
            rows.append(dict(target=target, model='xgboost', **dict(zip(keys, thresholds)),
                             binary_mae=mae, raw_mae=raw, delta_mae=mae-raw,
                             provenance='rerun_20260909', seed_count=3))
    grid = pd.DataFrame(rows)
    assert len(grid) == 972
    assert (grid.groupby(['target', 'model']).size() == 243).all()
    grid.to_csv(ROOT / 'threshold_grid_corrected.csv', index=False)
    sensitivity = grid.groupby(['target', 'model']).agg(
        runs=('delta_mae', 'size'), negative_rate=('delta_mae', lambda x: (x < 0).mean()),
        mean_delta=('delta_mae', 'mean'), median_delta=('delta_mae', 'median'),
        best_delta=('delta_mae', 'min'), worst_delta=('delta_mae', 'max')
    ).reset_index()
    sensitivity.to_csv(ROOT / 'threshold_summary.csv', index=False)
    main_rows = []
    for folder in sorted(Path('archive/weather_binary_future_matrix_fast').iterdir()):
        path = folder / 'metrics_summary.csv'
        if not path.exists():
            continue
        target, freq = folder.name.split('_')
        frame = pd.read_csv(path).rename(columns={'weather_representation': 'representation'})
        frame['target'], frame['interval_minutes'] = target, int(freq[:-1])
        if int(freq[:-1]) == 1440:
            frame = daily[daily.target == target].copy()
            frame['interval_minutes'] = 1440
        main_rows.append(frame)
    pd.concat(main_rows).to_csv(ROOT / 'main_matrix_summary.csv', index=False)
    (ROOT / 'replication_checks.json').write_text(json.dumps(checks, indent=2))
    print(sensitivity.to_string(index=False))
    print('Validated 972 target/model/threshold rows, 3 seeds each; daily baselines reproduced.')


if __name__ == '__main__':
    main()
