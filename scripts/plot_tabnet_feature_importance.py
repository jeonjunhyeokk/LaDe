"""TabNet feature_importances_ 상위 N개 막대그래프 (Kaggle scATAC-seq TabNet 3.3 방식, seed 평균 ± SD).

입력: train_weather_binary_hypothesis.py가 저장한 <task>/model_feature_importance.csv (raw+binary 표현).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

plt.rcParams.update({'font.family': 'Arial', 'svg.fonttype': 'none'})

GROUP_STYLE = {
    'history': ('#7f7f7f', 'Demand history'),
    'categorical_id': ('#ff7f0e', 'Region ID'),
    'calendar': ('#9467bd', 'Calendar'),
    'raw_numeric_weather': ('#1f77b4', 'Raw weather'),
    'binary_weather': ('#2ca02c', 'Binary weather'),
}


def plot_task(task_dir: Path, output: Path, top_n: int) -> None:
    df = pd.read_csv(task_dir / 'model_feature_importance.csv')
    df = df[df['model'] == 'tabnet']
    stats = (
        df.groupby(['feature', 'group'], as_index=False)['importance']
        .agg(mean='mean', sd='std')
        .sort_values('mean', ascending=False)
        .head(top_n)
        .iloc[::-1]
    )
    # A separate legend row keeps labels outside the plotting area in every export.
    fig, (legend_ax, ax) = plt.subplots(
        2, 1,
        figsize=(7, 0.28 * len(stats) + 2.3),
        gridspec_kw={'height_ratios': [0.95, 0.28 * len(stats) + 0.2]},
        layout='constrained',
    )
    legend_ax.set_axis_off()
    ax.barh(
        stats['feature'],
        stats['mean'],
        xerr=stats['sd'].fillna(0),
        color=[GROUP_STYLE.get(g, ('#8c564b', g))[0] for g in stats['group']],
        error_kw={'elinewidth': 0.8, 'capsize': 2},
    )
    ax.set_xlabel(f'TabNet feature importance (mean ± SD, {df["seed"].nunique()} seeds)')
    ax.grid(axis='x', alpha=0.25)
    shown = [g for g in GROUP_STYLE if g in set(stats['group'])]
    legend_ax.legend(
        handles=[plt.Rectangle((0, 0), 1, 1, color=GROUP_STYLE[g][0]) for g in shown],
        labels=[GROUP_STYLE[g][1] for g in shown],
        loc='center',
        ncol=2,
        fontsize=9,
        columnspacing=3.0,
        labelspacing=0.8,
        frameon=False,
    )
    fig.savefig(output, dpi=300)
    svg = output.with_suffix('.svg')
    fig.savefig(svg)
    # Outlined glyphs prevent Word from substituting fonts and shifting legend text.
    word_svg = svg.with_name(svg.stem + '-word.svg')
    with plt.rc_context({'svg.fonttype': 'path'}):
        fig.savefig(word_svg)
    plt.close(fig)
    for path in (svg, word_svg):
        path.write_text(path.read_text().replace(
            '<defs>', f'<title>TabNet feature importance ({task_dir.name})</title>'
            f'<desc>Top {top_n} TabNet feature_importances_ under raw plus binary weather; '
            'mean and SD across seeds.</desc><defs>', 1))
    print(f'Wrote {output}, {svg}, and {word_svg}')


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--input-root', type=Path, default=Path('archive/tabnet_main_comparison'))
    parser.add_argument('--tasks', default='pickup_1440m,delivery_1440m')
    parser.add_argument('--top-n', type=int, default=25)
    args = parser.parse_args()
    for task in args.tasks.split(','):
        task_dir = args.input_root / task.strip()
        plot_task(task_dir, task_dir / 'tabnet_feature_importance_top.png', args.top_n)


if __name__ == '__main__':
    main()
