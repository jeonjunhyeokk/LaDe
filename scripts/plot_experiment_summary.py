from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


OUT_DIR = Path('archive')
OUT_DIR.mkdir(exist_ok=True)
plt.style.use('ggplot')


def positive_only_mape(actual: pd.Series, pred: pd.Series) -> float:
    mask = actual > 0
    if not mask.any():
        return float('nan')
    return float((((actual[mask] - pred[mask]).abs()) / actual[mask]).mean() * 100)


def load_region_result(name: str):
    metrics = pd.read_json(OUT_DIR / f'xgboost_baseline_metrics_{name}.json', typ='series')
    preds = pd.read_csv(OUT_DIR / f'xgboost_baseline_predictions_{name}.csv')
    return {
        'name': name,
        'mae': float(metrics['mae']),
        'rmse': float(metrics['rmse']),
        'mape_pos': positive_only_mape(preds['order_count'], preds['prediction']),
        'zero_ratio': float((preds['order_count'] == 0).mean()),
    }


def load_city_vector_result():
    preds = pd.read_csv(OUT_DIR / 'city_vector_delivery_predictions.csv')
    cities = ['Chongqing', 'Hangzhou', 'Jilin', 'Shanghai', 'Yantai']
    rows = []
    for city in cities:
        actual = preds[f'actual_{city}']
        pred = preds[f'pred_{city}']
        mae = float((actual - pred).abs().mean())
        rmse = float((((actual - pred) ** 2).mean()) ** 0.5)
        mape_pos = positive_only_mape(actual, pred)
        rows.append({
            'city': city,
            'mae': mae,
            'rmse': rmse,
            'mape_pos': mape_pos,
            'mean_actual': float(actual.mean()),
            'mean_pred': float(pred.mean()),
            'zero_ratio': float((actual == 0).mean()),
        })
    return pd.DataFrame(rows)


def annotate_bars(ax, values, fmt='{:.3f}'):
    ymax = max(values) if len(values) else 0
    offset = ymax * 0.02 if ymax else 0.02
    for idx, val in enumerate(values):
        ax.text(idx, val + offset, fmt.format(val), ha='center', va='bottom', fontsize=9)


def plot_30min_feature_comparison() -> None:
    order = [
        ('lag_only', 'Lag only'),
        ('rolling_only', 'Rolling only'),
        ('lag_rolling', 'Lag + rolling'),
    ]
    results = [load_region_result(key) for key, _ in order]
    labels = [label for _, label in order]
    mae = [r['mae'] for r in results]
    rmse = [r['rmse'] for r in results]
    mape = [r['mape_pos'] for r in results]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), constrained_layout=True)
    colors = ['#4472c4', '#c0504d', '#70ad47']
    axes[0].bar(labels, mae, color=colors)
    axes[0].set_title('30-Min Baseline: MAE')
    axes[0].set_ylabel('MAE')
    annotate_bars(axes[0], mae, '{:.4f}')

    axes[1].bar(labels, rmse, color=colors)
    axes[1].set_title('30-Min Baseline: RMSE')
    axes[1].set_ylabel('RMSE')
    annotate_bars(axes[1], rmse, '{:.4f}')

    axes[2].bar(labels, mape, color=colors)
    axes[2].set_title('30-Min Baseline: MAPE (actual>0 only)')
    axes[2].set_ylabel('MAPE (%)')
    annotate_bars(axes[2], mape, '{:.2f}')

    for ax in axes:
        ax.tick_params(axis='x', rotation=10)
    fig.savefig(OUT_DIR / 'figure_30min_feature_comparison.png', dpi=180, bbox_inches='tight')
    plt.close(fig)


def plot_10min_lag_comparison() -> None:
    order = [
        ('lagonly_10_30_60', '10/30/60 lag'),
        ('lagonly_10_30_60_1d', '+ 1d lag'),
        ('lagonly_10_30_60_1d_7d', '+ 1d + 7d lag'),
        ('lagonly_10_30_60_1d_7d_plus_roll7d', '+ 1d + 7d lag + 7d mean'),
    ]
    results = [load_region_result(key) for key, _ in order]
    labels = [label for _, label in order]
    mae = [r['mae'] for r in results]
    rmse = [r['rmse'] for r in results]
    mape = [r['mape_pos'] for r in results]

    fig, axes = plt.subplots(1, 3, figsize=(17, 4.8), constrained_layout=True)
    axes[0].bar(labels, mae, color='#4472c4')
    axes[0].set_title('10-Min Feature Comparison: MAE')
    axes[0].set_ylabel('MAE')
    annotate_bars(axes[0], mae, '{:.4f}')

    axes[1].bar(labels, rmse, color='#ed7d31')
    axes[1].set_title('10-Min Feature Comparison: RMSE')
    axes[1].set_ylabel('RMSE')
    annotate_bars(axes[1], rmse, '{:.4f}')

    axes[2].bar(labels, mape, color='#5b9bd5')
    axes[2].set_title('10-Min Feature Comparison: MAPE (actual>0 only)')
    axes[2].set_ylabel('MAPE (%)')
    annotate_bars(axes[2], mape, '{:.2f}')

    for ax in axes:
        ax.tick_params(axis='x', rotation=18)
    fig.savefig(OUT_DIR / 'figure_10min_lag_comparison.png', dpi=180, bbox_inches='tight')
    plt.close(fig)


def plot_city_vector_comparison() -> None:
    city_df = load_city_vector_result()
    cities = city_df['city'].tolist()
    mean_actual = city_df['mean_actual'].tolist()
    mean_pred = city_df['mean_pred'].tolist()
    mape = city_df['mape_pos'].tolist()

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), constrained_layout=True)
    x = range(len(cities))
    width = 0.38
    axes[0].bar([i - width / 2 for i in x], mean_actual, width=width, label='Actual', color='#70ad47')
    axes[0].bar([i + width / 2 for i in x], mean_pred, width=width, label='Predicted', color='#ed7d31')
    axes[0].set_xticks(list(x))
    axes[0].set_xticklabels(cities, rotation=10)
    axes[0].set_title('City Vector: Mean Actual vs Predicted Delivery')
    axes[0].set_ylabel('Mean Delivery Count')
    axes[0].legend()

    axes[1].bar(cities, mape, color='#5b9bd5')
    axes[1].set_title('City Vector: MAPE by City (actual>0 only)')
    axes[1].set_ylabel('MAPE (%)')
    axes[1].tick_params(axis='x', rotation=10)
    annotate_bars(axes[1], mape, '{:.2f}')

    fig.savefig(OUT_DIR / 'figure_city_vector_comparison.png', dpi=180, bbox_inches='tight')
    plt.close(fig)


def write_presentation_notes() -> None:
    notes = '''# Visualization Notes for Presentation

## Why MAPE is filtered
- The demand series contains many zero-demand intervals.
- In the current prediction files, the zero-demand ratio is roughly 54% in the 30-minute setting and about 60% in the 10-minute setting.
- Standard MAPE is undefined when the actual value is zero, so the charts use `MAPE (actual > 0 only)`.
- In the presentation, it is safer to say "filtered MAPE" or "MAPE on positive-demand intervals" rather than plain MAPE.

## Main talking points
### 1. 30-minute region baseline
- `lag + rolling` is the best among the three feature families.
- `rolling-only` is the weakest, which means smoothed history alone is not enough.
- `lag-only` is already strong, showing that short-term demand history is important.
- The combination performs best because it captures both immediate fluctuations and local trend.

### 2. 10-minute lag horizon experiment
- Adding the 1-day lag improves MAE, RMSE, and filtered MAPE compared with using only 10/30/60-minute lags.
- Adding the 7-day lag alone gives only a limited extra gain.
- The best result is obtained when the 7-day rolling mean is added.
- This suggests that weekly seasonality exists, but it is captured better by a smoothed weekly statistic than by a single 7-day lag point.

### 3. City vector forecasting
- The city-vector model predicts demand across the five cities at each timestamp.
- High-demand cities such as Chongqing, Hangzhou, and Shanghai dominate the absolute error.
- Smaller-demand cities are easier in absolute terms, but percentage errors can still look unstable when the base demand is very small.
- This model is useful for comparing relative rider demand across cities and supporting rider allocation decisions.

## Suggested wording
- "We report MAE and RMSE as primary error metrics and additionally report filtered MAPE on positive-demand intervals due to the large number of zero-demand buckets."
- "The 1-day lag consistently improved short-horizon forecasting, while a 7-day rolling mean was more effective than a 7-day lag alone for capturing weekly seasonality."
'''
    (OUT_DIR / 'presentation_notes_mape.md').write_text(notes, encoding='utf-8')


def main() -> None:
    plot_30min_feature_comparison()
    plot_10min_lag_comparison()
    plot_city_vector_comparison()
    write_presentation_notes()
    print('Wrote PNG figures and presentation notes to archive/')


if __name__ == '__main__':
    main()
