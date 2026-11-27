from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ARCHIVE = Path('archive')
SUMMARY_FILES = {
    '1d': ARCHIVE / 't1_t2_t3_pickup_1d_models_summary.csv',
    '1w': ARCHIVE / 't1_t2_t3_pickup_1w_models_summary.csv',
}
KEY_STAGES = [
    'T0_history_only',
    'T1_basic_calendar',
    'T2_basic_calendar_weather_raw',
    'T2_basic_calendar_weather_binary',
    'T3_basic_calendar_binary_weather_aq_raw',
    'T3_basic_calendar_binary_weather_aq_binary',
    'T3_basic_calendar_binary_weather_aq_all',
]
STAGE_LABELS = {
    'T0_history_only': 'T0',
    'T1_basic_calendar': 'T1-basic',
    'T2_basic_calendar_weather_raw': 'T2-raw',
    'T2_basic_calendar_weather_binary': 'T2-binary',
    'T3_basic_calendar_binary_weather_aq_raw': 'T3-AQ raw',
    'T3_basic_calendar_binary_weather_aq_binary': 'T3-AQ binary',
    'T3_basic_calendar_binary_weather_aq_all': 'T3-AQ all',
}
MODEL_LABELS = {
    'hist_gradient_boosting': 'HGB',
    'xgboost': 'XGBoost',
    'random_forest': 'RF',
    'naive_previous_slot': 'Naive slot',
    'naive_previous_day': 'Naive day',
    'naive_previous_week': 'Naive week',
}
METRICS = ['mae', 'rmse', 'wape', 'smape']


def load_overview() -> pd.DataFrame:
    frames = []
    for interval, path in SUMMARY_FILES.items():
        df = pd.read_csv(path)
        df['interval'] = interval
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    keep = df['stage'].isin(KEY_STAGES) | df['model'].str.startswith('naive_previous_')
    df = df[keep].copy()
    df['stage_label'] = df['stage'].map(STAGE_LABELS)
    naive_mask = df['model'].str.startswith('naive_previous_')
    df.loc[naive_mask, 'stage_label'] = df.loc[naive_mask, 'model'].map(MODEL_LABELS)
    df['model_label'] = df['model'].map(MODEL_LABELS).fillna(df['model'])
    df.to_csv(ARCHIVE / 'model_comparison_overview.csv', index=False)
    return df


def best_model_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for interval, interval_df in df.groupby('interval'):
        for model, model_df in interval_df.groupby('model'):
            best = model_df.sort_values(['mae', 'rmse']).iloc[0]
            rows.append(
                {
                    'interval': interval,
                    'model': MODEL_LABELS.get(model, model),
                    'best_stage': best.stage_label,
                    'mae': best.mae,
                    'rmse': best.rmse,
                    'wape': best.wape,
                    'smape': best.smape,
                }
            )
    out = pd.DataFrame(rows).sort_values(['interval', 'mae']).reset_index(drop=True)
    out.to_csv(ARCHIVE / 'model_comparison_best_table.csv', index=False)
    return out


def pivot_metric(df: pd.DataFrame, interval: str, metric: str) -> pd.DataFrame:
    part = df[df['interval'] == interval].copy()
    order_models = ['HGB', 'XGBoost', 'RF', 'Naive slot', 'Naive day', 'Naive week']
    order_stages = [
        'T0',
        'T1-basic',
        'T2-raw',
        'T2-binary',
        'T3-AQ raw',
        'T3-AQ binary',
        'T3-AQ all',
        'Naive slot',
        'Naive day',
        'Naive week',
    ]
    pivot = part.pivot_table(
        index='model_label',
        columns='stage_label',
        values=metric,
        aggfunc='min',
    )
    return pivot.reindex(index=order_models, columns=order_stages)


def draw_heatmap(ax, data: pd.DataFrame, title: str) -> None:
    values = data.to_numpy(dtype=float)
    masked = np.ma.masked_invalid(values)
    image = ax.imshow(masked, cmap='YlGnBu_r', aspect='auto')
    ax.set_title(title)
    ax.set_xticks(np.arange(data.shape[1]))
    ax.set_xticklabels(data.columns, rotation=35, ha='right')
    ax.set_yticks(np.arange(data.shape[0]))
    ax.set_yticklabels(data.index)
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            value = values[i, j]
            if np.isfinite(value):
                ax.text(j, i, f'{value:.2f}', ha='center', va='center', fontsize=8)
    return image


def plot_heatmaps(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(15, 9))
    specs = [('1d', 'mae'), ('1d', 'wape'), ('1w', 'mae'), ('1w', 'wape')]
    for ax, (interval, metric) in zip(axes.ravel(), specs):
        data = pivot_metric(df, interval, metric)
        draw_heatmap(ax, data, f'Pickup {interval} {metric.upper()}')
    fig.suptitle('Model and Feature-Stage Comparison: Lower Is Better', fontsize=16)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(ARCHIVE / 'model_comparison_mae_wape_heatmap.png', dpi=180)
    plt.close(fig)


def plot_best_metric_panel(best: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14, 8))
    for ax, metric in zip(axes.ravel(), METRICS):
        labels = [f'{row.interval}\n{row.model}' for row in best.itertuples()]
        values = best[metric]
        colors = ['#2f7d62' if 'HGB' in label else '#4f6f9f' for label in labels]
        ax.bar(labels, values, color=colors)
        ax.set_title(metric.upper())
        ax.tick_params(axis='x', labelrotation=35)
        ax.grid(axis='y', alpha=0.25)
    fig.suptitle('Best Stage per Model Across Four Metrics', fontsize=16)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(ARCHIVE / 'model_comparison_best_metrics.png', dpi=180)
    plt.close(fig)


def plot_binary_gain(df: pd.DataFrame) -> None:
    rows = []
    for interval, interval_df in df.groupby('interval'):
        for model in ['hist_gradient_boosting', 'xgboost', 'random_forest']:
            model_df = interval_df[interval_df['model'] == model]
            t1 = model_df[model_df['stage'] == 'T1_basic_calendar']
            binary = model_df[model_df['stage'] == 'T2_basic_calendar_weather_binary']
            if t1.empty or binary.empty:
                continue
            t1_row = t1.iloc[0]
            binary_row = binary.iloc[0]
            rows.append(
                {
                    'interval': interval,
                    'model': MODEL_LABELS[model],
                    'mae_gain': (t1_row.mae - binary_row.mae) / t1_row.mae * 100,
                    'wape_gain': (t1_row.wape - binary_row.wape) / t1_row.wape * 100,
                }
            )
    gain = pd.DataFrame(rows)
    gain.to_csv(ARCHIVE / 'model_comparison_binary_gain.csv', index=False)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for ax, metric in zip(axes, ['mae_gain', 'wape_gain']):
        labels = [f'{row.interval}\n{row.model}' for row in gain.itertuples()]
        colors = ['#2f7d62' if value >= 0 else '#9f4f4f' for value in gain[metric]]
        ax.bar(labels, gain[metric], color=colors)
        ax.axhline(0, color='#333333', linewidth=1)
        ax.set_title(metric.replace('_', ' ').upper())
        ax.set_ylabel('Improvement vs T1-basic (%)')
        ax.grid(axis='y', alpha=0.25)
    fig.suptitle('Binary Weather Gain by Model', fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(ARCHIVE / 'model_comparison_binary_weather_gain.png', dpi=180)
    plt.close(fig)


def plot_t3_incremental_gain(df: pd.DataFrame) -> None:
    rows = []
    for interval, interval_df in df.groupby('interval'):
        for model in ['hist_gradient_boosting', 'xgboost', 'random_forest']:
            model_df = interval_df[interval_df['model'] == model]
            t2 = model_df[model_df['stage'] == 'T2_basic_calendar_weather_binary']
            if t2.empty:
                continue
            t2_row = t2.iloc[0]
            for stage in [
                'T3_basic_calendar_binary_weather_aq_raw',
                'T3_basic_calendar_binary_weather_aq_binary',
                'T3_basic_calendar_binary_weather_aq_all',
            ]:
                t3 = model_df[model_df['stage'] == stage]
                if t3.empty:
                    continue
                t3_row = t3.iloc[0]
                rows.append(
                    {
                        'interval': interval,
                        'model': MODEL_LABELS[model],
                        'stage': STAGE_LABELS[stage],
                        'mae_gain': (t2_row.mae - t3_row.mae) / t2_row.mae * 100,
                        'wape_gain': (t2_row.wape - t3_row.wape) / t2_row.wape * 100,
                    }
                )
    gain = pd.DataFrame(rows)
    gain.to_csv(ARCHIVE / 'model_comparison_t3_aq_gain.csv', index=False)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2), sharey=True)
    for ax, interval in zip(axes, ['1d', '1w']):
        part = gain[gain['interval'] == interval].copy()
        labels = [f'{row.model}\n{row.stage.replace("T3-AQ ", "")}' for row in part.itertuples()]
        colors = ['#2f7d62' if value >= 0 else '#9f4f4f' for value in part['mae_gain']]
        ax.bar(labels, part['mae_gain'], color=colors)
        ax.axhline(0, color='#333333', linewidth=1)
        ax.set_title(f'Pickup {interval}: T3 AQI Gain vs T2-binary')
        ax.set_ylabel('MAE improvement (%)')
        ax.tick_params(axis='x', labelrotation=35)
        ax.grid(axis='y', alpha=0.25)
    fig.tight_layout()
    fig.savefig(ARCHIVE / 'model_comparison_t3_aq_gain.png', dpi=180)
    plt.close(fig)


def main() -> None:
    df = load_overview()
    best = best_model_table(df)
    plot_heatmaps(df)
    plot_best_metric_panel(best)
    plot_binary_gain(df)
    plot_t3_incremental_gain(df)
    print('Wrote:')
    print(ARCHIVE / 'model_comparison_overview.csv')
    print(ARCHIVE / 'model_comparison_best_table.csv')
    print(ARCHIVE / 'model_comparison_mae_wape_heatmap.png')
    print(ARCHIVE / 'model_comparison_best_metrics.png')
    print(ARCHIVE / 'model_comparison_binary_weather_gain.png')
    print(ARCHIVE / 'model_comparison_t3_aq_gain.csv')
    print(ARCHIVE / 'model_comparison_t3_aq_gain.png')


if __name__ == '__main__':
    main()
