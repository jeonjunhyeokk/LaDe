from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ARCHIVE = Path('archive')
SUMMARY_SPECS = [
    ('pickup', '30min', ARCHIVE / 'weather_ablation_30min_summary.csv'),
    ('delivery', '30min', ARCHIVE / 'weather_ablation_delivery_30min_summary.csv'),
    ('pickup', '1h', ARCHIVE / 'weather_ablation_pickup_1h_summary.csv'),
    ('delivery', '1h', ARCHIVE / 'weather_ablation_delivery_1h_summary.csv'),
    ('pickup', '1d', ARCHIVE / 'weather_ablation_pickup_1d_summary.csv'),
    ('delivery', '1d', ARCHIVE / 'weather_ablation_delivery_1d_summary.csv'),
    ('pickup', '1w', ARCHIVE / 'weather_ablation_pickup_1w_summary.csv'),
    ('delivery', '1w', ARCHIVE / 'weather_ablation_delivery_1w_summary.csv'),
]


def load_overview() -> pd.DataFrame:
    rows = []
    for target, interval, path in SUMMARY_SPECS:
        df = pd.read_csv(path)
        baseline = df[df['combo'] == 'none'].iloc[0]
        best = df.sort_values(['mae', 'rmse']).iloc[0]
        rows.append(
            {
                'target': target,
                'interval': interval,
                'label': f'{target}-{interval}',
                'baseline_combo': 'none',
                'baseline_mae': baseline['mae'],
                'baseline_rmse': baseline['rmse'],
                'baseline_mape': baseline['mape_positive'],
                'best_combo': best['combo'],
                'best_mae': best['mae'],
                'best_rmse': best['rmse'],
                'best_mape': best['mape_positive'],
                'delta_mae': best['mae'] - baseline['mae'],
                'delta_rmse': best['rmse'] - baseline['rmse'],
                'delta_mape': best['mape_positive'] - baseline['mape_positive'],
                'improve_mae_pct': (baseline['mae'] - best['mae']) / baseline['mae'] * 100,
                'improve_rmse_pct': (baseline['rmse'] - best['rmse']) / baseline['rmse'] * 100,
                'improve_mape_pct': (baseline['mape_positive'] - best['mape_positive']) / baseline['mape_positive'] * 100,
            }
        )
    return pd.DataFrame(rows)


def plot_improvement(df: pd.DataFrame, output: Path) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(14, 12), sharex=True)
    metrics = [
        ('improve_mae_pct', 'MAE improvement (%)'),
        ('improve_rmse_pct', 'RMSE improvement (%)'),
        ('improve_mape_pct', 'Filtered MAPE improvement (%)'),
    ]
    colors = ['#1f77b4' if v >= 0 else '#d62728' for v in df['improve_mae_pct']]
    for ax, (col, title) in zip(axes, metrics):
        vals = df[col]
        ax.bar(df['label'], vals, color=['#1f77b4' if v >= 0 else '#d62728' for v in vals])
        ax.axhline(0, color='black', linewidth=0.8)
        ax.set_ylabel(title)
        ax.set_title(title)
        ax.tick_params(axis='x', rotation=30)
    fig.suptitle('Weather Feature Effect by Target and Time Interval', fontsize=16)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    fig.savefig(output, dpi=200)
    plt.close(fig)


def plot_baseline_vs_best(df: pd.DataFrame, output: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    metrics = [
        ('baseline_mae', 'best_mae', 'MAE'),
        ('baseline_rmse', 'best_rmse', 'RMSE'),
        ('baseline_mape', 'best_mape', 'Filtered MAPE'),
    ]
    x = range(len(df))
    width = 0.38
    for ax, (base_col, best_col, title) in zip(axes, metrics):
        ax.bar([i - width / 2 for i in x], df[base_col], width=width, label='No weather', color='#7f7f7f')
        ax.bar([i + width / 2 for i in x], df[best_col], width=width, label='Best weather', color='#2ca02c')
        ax.set_xticks(list(x))
        ax.set_xticklabels(df['label'], rotation=30, ha='right')
        ax.set_title(title)
    axes[0].legend()
    fig.suptitle('Baseline vs Best Weather Setting', fontsize=16)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(output, dpi=200)
    plt.close(fig)


def build_notes(df: pd.DataFrame, output: Path) -> None:
    lines = ['# Weather Ablation Summary', '']
    for _, row in df.iterrows():
        direction = 'improved' if row['delta_mae'] < 0 else 'worsened' if row['delta_mae'] > 0 else 'matched'
        lines.append(
            f"- `{row['label']}`: best combo `{row['best_combo']}` {direction} MAE from {row['baseline_mae']:.4f} to {row['best_mae']:.4f} "
            f"({row['improve_mae_pct']:.2f}%), RMSE from {row['baseline_rmse']:.4f} to {row['best_rmse']:.4f} ({row['improve_rmse_pct']:.2f}%), "
            f"filtered MAPE from {row['baseline_mape']:.4f} to {row['best_mape']:.4f} ({row['improve_mape_pct']:.2f}%)."
        )
    lines += [
        '',
        '## Key Takeaways',
        '',
    ]
    pickup = df[df['target'] == 'pickup']
    delivery = df[df['target'] == 'delivery']
    pickup_better = int((pickup['delta_mae'] < 0).sum())
    delivery_better = int((delivery['delta_mae'] < 0).sum())
    lines.append(f'- Pickup tasks improved in {pickup_better} out of {len(pickup)} intervals.')
    lines.append(f'- Delivery tasks improved in {delivery_better} out of {len(delivery)} intervals.')
    best_pickup = pickup.sort_values('improve_mae_pct', ascending=False).iloc[0]
    worst_delivery = delivery.sort_values('improve_mae_pct', ascending=True).iloc[0]
    lines.append(
        f"- Strongest positive weather effect: `{best_pickup['label']}` with `{best_pickup['best_combo']}` ({best_pickup['improve_mae_pct']:.2f}% MAE improvement)."
    )
    lines.append(
        f"- Weakest delivery case: `{worst_delivery['label']}` where weather changed MAE by {worst_delivery['improve_mae_pct']:.2f}% with `{worst_delivery['best_combo']}`."
    )
    output.write_text('\n'.join(lines), encoding='utf-8')


def main() -> None:
    overview = load_overview().sort_values(['target', 'interval']).reset_index(drop=True)
    overview.to_csv(ARCHIVE / 'weather_ablation_overview.csv', index=False)
    plot_improvement(overview, ARCHIVE / 'weather_ablation_improvement.png')
    plot_baseline_vs_best(overview, ARCHIVE / 'weather_ablation_baseline_vs_best.png')
    build_notes(overview, ARCHIVE / 'weather_ablation_notes.md')
    print(overview.to_string(index=False))
    print(f'Wrote {ARCHIVE / "weather_ablation_overview.csv"}')


if __name__ == '__main__':
    main()
