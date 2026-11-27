"""Update paper figures while preserving the source diagrams' geometry."""
from pathlib import Path
import os
os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/lade-matplotlib')
from lxml import etree as E
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import resvg_py

OUT = Path('docs/figures/reference-revision-2026-09-09')
SOURCE = Path('docs/reference-final-review-2026-09-09/media')
DATA = Path('archive/reference_revision_20260909')
plt.rcParams.update({'font.family': 'Arial', 'svg.fonttype': 'none',
                     'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False})


def decorate(path, title, desc):
    root = E.fromstring(path.read_bytes())
    ns = '{http://www.w3.org/2000/svg}'
    t = E.Element(ns+'title');t.text = title
    d = E.Element(ns+'desc');d.text = desc
    root.insert(0, d);root.insert(0, t)
    path.write_bytes(E.tostring(root, xml_declaration=True, encoding='utf-8'))


def diagram(source, target, changes):
    root = E.fromstring((SOURCE/source).read_bytes())
    found = set()
    for e in root.iter():
        if e.text in changes:
            found.add(e.text)
            e.text = changes[e.text]
    assert found == set(changes), set(changes)-found
    path = OUT/target
    path.write_bytes(E.tostring(root, encoding='utf-8'))
    decorate(path, target.replace('.svg', ''),
             'Historical weather representation study. Original node positions and arrows retained.')
    path.with_suffix('.png').write_bytes(resvg_py.svg_to_bytes(svg_path=str(path), zoom=1.8))


def save(fig, name, title, desc):
    fig.savefig(OUT/f'{name}.svg', bbox_inches='tight')
    fig.savefig(OUT/f'{name}.png', dpi=180, bbox_inches='tight')
    decorate(OUT/f'{name}.svg', title, desc)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    diagram('image2.svg', 'fig1-framework.svg', {
        'Hourly weather': 'Historical hourly weather',
        'Predictive contribution': 'Feature importance',
        'Feature-group contributions': 'Feature-group importance',
        'Group permutation': 'Joint group permutation',
        'Validation ΔMAE · RQ3': 'Test ΔMAE · RQ3',
    })
    diagram('image4.svg', 'fig2-preprocessing.svg', {
        'Hourly city weather': 'Historical city weather',
        'Precipitation: sum; other fields: mean': 'Daily: numeric summaries + state shares',
    })
    matrix = pd.read_csv(DATA/'main_matrix_summary.csv')
    reps = ['none', 'raw_numeric', 'binary', 'raw_plus_binary']
    labels = ['None', 'Raw numeric', 'Binary-derived', 'Raw + binary']
    colors = ['#87949f', '#4c78a8', '#f58518', '#54a24b']
    models = ['hist_gradient_boosting', 'xgboost']
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    for i, target in enumerate(['pickup', 'delivery']):
        for j, interval in enumerate([30, 60, 1440]):
            ax = axes[i, j]
            for k, rep in enumerate(reps):
                part = matrix[(matrix.target == target) & (matrix.interval_minutes == interval)
                              & (matrix.representation == rep)].set_index('model')
                vals = part.reindex(models).mae_mean.to_numpy()
                ax.bar(np.arange(2)+(k-1.5)*.19, vals, width=.18,
                       color=colors[k], label=labels[k])
            ax.set_xticks([0, 1], ['HGB', 'XGBoost'])
            ax.set_title(f'{target.title()} · '+{30:'30 min',60:'1 h',1440:'1 day'}[interval])
            ax.set_ylabel('MAE (completed events)')
            ax.grid(axis='y', alpha=.2);ax.set_axisbelow(True)
    fig.legend(*axes[0,0].get_legend_handles_labels(), loc='upper center', ncol=4,
               frameon=False, bbox_to_anchor=(.5, 1.02))
    fig.tight_layout(rect=[0,0,1,.96])
    save(fig, 'fig3-absolute-performance', 'Absolute MAE by prediction task',
         'Test MAE averaged over seeds 42, 7, 2024. Y-axis scales differ by panel.')

    # Recompute the unchanged baseline effects and provide adequate label margins.
    tasks = [(target, interval) for target in ['pickup', 'delivery']
             for interval in [30, 60, 1440]]
    values = []
    for target, interval in tasks:
        part = matrix[(matrix.target == target) & (matrix.interval_minutes == interval)]
        lookup = part.set_index(['model', 'representation']).wape_mean
        values.append([lookup.loc[(model, rep)]-lookup.loc[(model, 'none')]
                       for model in models for rep in reps[1:]])
    values = np.asarray(values)
    fig, ax = plt.subplots(figsize=(13, 7))
    limit = np.max(np.abs(values))
    im = ax.imshow(values, cmap='RdBu_r', vmin=-limit, vmax=limit, aspect='auto')
    for i in range(6):
        for j in range(6):
            ax.text(j, i, f'{values[i,j]:+.3f}', ha='center', va='center',
                    color='white' if abs(values[i,j]) > limit*.65 else '#222222')
    ax.set_xticks(range(6), ['HGB\nRaw', 'HGB\nBinary', 'HGB\nRaw + binary',
                              'XGBoost\nRaw', 'XGBoost\nBinary', 'XGBoost\nRaw + binary'])
    ax.set_yticks(range(6), ['Pickup 30 min','Pickup 1 h','Pickup 1 day',
                            'Delivery 30 min','Delivery 1 h','Delivery 1 day'])
    ax.axhline(2.5,color='#555555',linewidth=1)
    ax.axvline(2.5,color='#555555',linewidth=1)
    ax.set_title('Weather representation effects by target and aggregation interval', pad=16)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.colorbar(im, ax=ax, pad=.025).set_label('WAPE difference from none (p.p.)')
    fig.tight_layout()
    save(fig, 'fig4-baseline-effects', 'WAPE differences from the no-weather baseline',
         'Percentage-point differences on identical evaluation samples; negative is better.')

    tab = pd.read_csv('archive/weather_binary_tabnet_stability_pickup_1440m/'
                      'model_group_importance.csv').set_index('group')
    order=['history','categorical_id','calendar','binary_weather','raw_numeric_weather']
    fig, ax = plt.subplots(figsize=(13,7))
    ax.bar(np.arange(5), tab.loc[order,'importance_mean'],
           yerr=tab.loc[order,'importance_std'], capsize=5,
           color=['#87949f','#f58518','#9467bd','#27816c','#4c78a8'])
    ax.set_xticks(np.arange(5), ['History','Categorical ID','Calendar',
                                'Binary-derived weather','Raw numeric weather'],
                  rotation=15,ha='right')
    ax.set_ylabel('Summed normalized feature importance')
    ax.set_title('TabNet · daily pickup · raw + binary\nMean ± SD across 15 seeds')
    ax.set_ylim(-.045,.7);ax.axhline(0,color='#555555',linewidth=.8)
    ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig,'fig5-tabnet-importance','TabNet group importance, mean and standard deviation',
         'Error bars denote seed standard deviations, not confidence intervals; '
         'a negative lower error bar does not indicate negative observed importance.')


if __name__ == '__main__':
    main()
