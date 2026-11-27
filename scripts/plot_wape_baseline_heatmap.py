"""Fig. 3: WAPE difference from the no-weather baseline for HGB, XGBoost and TabNet.

Trees: archive/reference_revision_20260909/main_matrix_summary.csv (same source as the previous Fig. 3).
TabNet: archive/tabnet_main_comparison_seedfix/<task>/metrics_by_run.csv (seeds 42, 7, 2024).
"""
import os
os.environ.setdefault('MPLCONFIGDIR', '/tmp/matplotlib')
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path('docs/figures/reference-revision-2026-09-09/fig3-baseline-effects-with-tabnet')
STAGE = {'T0_baseline': 'none', 'T2_raw_numeric_weather': 'raw_numeric',
         'T2_binary_weather': 'binary', 'T2_raw_plus_binary_weather': 'raw_plus_binary'}
REPS = ['raw_numeric', 'binary', 'raw_plus_binary']
TASKS = [(t, i) for t in ['pickup', 'delivery'] for i in [30, 60, 1440]]

tree = pd.read_csv('archive/reference_revision_20260909/main_matrix_summary.csv')
tab = pd.concat(
    pd.read_csv(f'archive/tabnet_main_comparison_seedfix/{t}_{i}m/metrics_by_run.csv')
    .assign(target=t, interval_minutes=i)
    for t, i in TASKS
)
tab['representation'] = tab['stage'].map(STAGE)
tab = tab.groupby(['target', 'interval_minutes', 'model', 'representation'], as_index=False)['wape'].mean()
wape = pd.concat([tree.rename(columns={'wape_mean': 'wape'}), tab]).set_index(
    ['target', 'interval_minutes', 'model', 'representation'])['wape']

models = ['hist_gradient_boosting', 'xgboost', 'tabnet']
values = np.array([[wape[(t, i, m, r)] - wape[(t, i, m, 'none')] for m in models for r in REPS]
                   for t, i in TASKS])
assert abs(values[2, 1] - 0.068) < 1e-3  # previous Fig. 3: pickup 1 day HGB binary = +0.068 p.p.

plt.rcParams.update({'font.size': 13, 'font.family': 'Arial', 'svg.fonttype': 'none'})
fig, ax = plt.subplots(figsize=(16, 7))
limit = np.max(np.abs(values))
im = ax.imshow(values, cmap='RdBu_r', vmin=-limit, vmax=limit, aspect='auto')
for r in range(values.shape[0]):
    for c in range(values.shape[1]):
        ax.text(c, r, f'{values[r, c]:+.3f}', ha='center', va='center',
                color='white' if abs(values[r, c]) > limit * .65 else '#222222')
names = {'hist_gradient_boosting': 'HGB', 'xgboost': 'XGBoost', 'tabnet': 'TabNet'}
ax.set_xticks(range(9), [f'{names[m]}\n{l}' for m in models for l in ['Raw', 'Binary', 'Raw + binary']])
ax.set_yticks(range(6), ['Pickup 30 min', 'Pickup 1 h', 'Pickup 1 day',
                         'Delivery 30 min', 'Delivery 1 h', 'Delivery 1 day'])
ax.axhline(2.5, color='#555555', linewidth=1)
for x in (2.5, 5.5):
    ax.axvline(x, color='#555555', linewidth=1)
ax.tick_params(length=0)
for spine in ax.spines.values():
    spine.set_visible(False)
fig.colorbar(im, ax=ax, pad=.02).set_label('WAPE difference from none (p.p.)')
fig.tight_layout()
fig.savefig(OUT.with_suffix('.png'), dpi=300, bbox_inches='tight')
fig.savefig(OUT.with_suffix('.svg'), bbox_inches='tight')
svg = OUT.with_suffix('.svg')
svg.write_text(svg.read_text().replace('<defs>', '<title>WAPE differences from the no-weather baseline</title>'
               '<desc>Percentage-point WAPE differences from none for HGB, XGBoost and TabNet; '
               'mean of seeds 42, 7, 2024; negative is better.</desc><defs>', 1))
print(f'Wrote {OUT}.png/.svg')
