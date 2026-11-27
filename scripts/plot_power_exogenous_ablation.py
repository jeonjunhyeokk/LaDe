from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ARCHIVE = Path('archive')
INPUT = ARCHIVE / 'power_exogenous_ablation_summary.csv'
STAGE_ORDER = ['T0_history_only', 'T1_calendar', 'T2_weather', 'T3_ev_charging']
STAGE_LABELS = {
    'T0_history_only': 'T0\nHistory',
    'T1_calendar': 'T1\nCalendar',
    'T2_weather': 'T2\nWeather',
    'T3_ev_charging': 'T3\nEV charging',
}
MODEL_LABELS = {
    'hist_gradient_boosting': 'HGB',
    'xgboost': 'XGBoost',
    'random_forest': 'RF',
}


def load() -> pd.DataFrame:
    df = pd.read_csv(INPUT)
    df = df[df['model'].isin(MODEL_LABELS)].copy()
    df['model_label'] = df['model'].map(MODEL_LABELS)
    return df


def build_overview(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (interval, model), group in df.groupby(['interval', 'model']):
        lookup = {row.stage: row for row in group.itertuples(index=False)}
        if 'T1_calendar' not in lookup or 'T2_weather' not in lookup:
            continue
        t0 = lookup['T0_history_only']
        t1 = lookup['T1_calendar']
        t2 = lookup['T2_weather']
        t3 = lookup['T3_ev_charging']
        rows.append(
            {
                'interval': interval,
                'model': MODEL_LABELS.get(model, model),
                't0_mae': t0.mae,
                't1_mae': t1.mae,
                't2_mae': t2.mae,
                't3_mae': t3.mae,
                't2_weather_gain_vs_t1_mae_pct': (t1.mae - t2.mae) / t1.mae * 100,
                't2_weather_gain_vs_t1_wape_pct': (t1.wape - t2.wape) / t1.wape * 100,
                't3_ev_gain_vs_t2_mae_pct': (t2.mae - t3.mae) / t2.mae * 100,
                't3_ev_gain_vs_t2_wape_pct': (t2.wape - t3.wape) / t2.wape * 100,
                'best_stage': group.sort_values(['mae', 'rmse']).iloc[0]['stage'],
                'best_mae': group['mae'].min(),
                'best_wape': group.loc[group['mae'].idxmin(), 'wape'],
            }
        )
    out = pd.DataFrame(rows)
    out.to_csv(ARCHIVE / 'power_exogenous_ablation_overview.csv', index=False)
    return out


def plot_stage_mae(df: pd.DataFrame) -> None:
    hgb = df[df['model'] == 'hist_gradient_boosting'].copy()
    hgb = hgb[hgb['stage'].isin(STAGE_ORDER)]
    hgb['stage_order'] = hgb['stage'].map({stage: i for i, stage in enumerate(STAGE_ORDER)})
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
    for ax, interval in zip(axes, ['1h', '1d', '1w']):
        part = hgb[hgb['interval'] == interval].sort_values('stage_order')
        ax.bar([STAGE_LABELS[s] for s in part['stage']], part['mae'], color=['#6b7280', '#4f6f9f', '#2f7d62', '#b7791f'])
        ax.set_title(f'Power demand {interval}: HGB MAE')
        ax.set_ylabel('MAE')
        ax.grid(axis='y', alpha=0.25)
    fig.tight_layout()
    fig.savefig(ARCHIVE / 'power_exogenous_stage_mae.png', dpi=180)
    plt.close(fig)


def plot_weather_gain(overview: pd.DataFrame) -> None:
    order = {'1h': 0, '1d': 1, '1w': 2}
    plot_df = overview.sort_values(['model', 'interval'], key=lambda s: s.map(order) if s.name == 'interval' else s)
    labels = [f'{row.interval}\n{row.model}' for row in plot_df.itertuples()]
    fig, ax = plt.subplots(figsize=(12, 5.2))
    ax.bar(labels, plot_df['t2_weather_gain_vs_t1_mae_pct'], color='#2f7d62')
    ax.axhline(0, color='#333333', linewidth=1)
    ax.set_title('Weather Gain Over Calendar Baseline')
    ax.set_ylabel('MAE improvement vs T1-calendar (%)')
    ax.grid(axis='y', alpha=0.25)
    fig.tight_layout()
    fig.savefig(ARCHIVE / 'power_weather_gain_by_horizon_model.png', dpi=180)
    plt.close(fig)


def plot_ev_gain(overview: pd.DataFrame) -> None:
    order = {'1h': 0, '1d': 1, '1w': 2}
    plot_df = overview.sort_values(['model', 'interval'], key=lambda s: s.map(order) if s.name == 'interval' else s)
    labels = [f'{row.interval}\n{row.model}' for row in plot_df.itertuples()]
    colors = ['#2f7d62' if value >= 0 else '#9f4f4f' for value in plot_df['t3_ev_gain_vs_t2_mae_pct']]
    fig, ax = plt.subplots(figsize=(12, 5.2))
    ax.bar(labels, plot_df['t3_ev_gain_vs_t2_mae_pct'], color=colors)
    ax.axhline(0, color='#333333', linewidth=1)
    ax.set_title('EV Charging Proxy Gain Over Weather Baseline')
    ax.set_ylabel('MAE improvement vs T2-weather (%)')
    ax.grid(axis='y', alpha=0.25)
    fig.tight_layout()
    fig.savefig(ARCHIVE / 'power_ev_gain_by_horizon_model.png', dpi=180)
    plt.close(fig)


def main() -> None:
    df = load()
    overview = build_overview(df)
    plot_stage_mae(df)
    plot_weather_gain(overview)
    plot_ev_gain(overview)
    print('Wrote:')
    print(ARCHIVE / 'power_exogenous_ablation_overview.csv')
    print(ARCHIVE / 'power_exogenous_stage_mae.png')
    print(ARCHIVE / 'power_weather_gain_by_horizon_model.png')
    print(ARCHIVE / 'power_ev_gain_by_horizon_model.png')


if __name__ == '__main__':
    main()
