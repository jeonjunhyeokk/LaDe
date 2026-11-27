from __future__ import annotations

import argparse
import json
import os
import platform
import random
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler

from train_calendar_weather_ablation import add_calendar_features, calendar_feature_cols
from train_xgboost_weather_ablation import (
    BINARY_WEATHER,
    RAW_WEATHER,
    aggregate_weather_to_freq,
    demand_bucket,
    expand_dense_grid,
    make_model,
    parse_minutes_list,
    regression_metrics,
    split_by_time,
)

try:
    from pytorch_tabnet.tab_model import TabNetRegressor
    import torch
except ModuleNotFoundError:
    TabNetRegressor = None
    torch = None


HYPOTHESIS_STAGES = [
    {
        'stage': 'T0_baseline',
        'weather_representation': 'none',
        'weather_cols': [],
    },
    {
        'stage': 'T2_raw_numeric_weather',
        'weather_representation': 'raw_numeric',
        'weather_cols': RAW_WEATHER,
    },
    {
        'stage': 'T2_binary_weather',
        'weather_representation': 'binary',
        'weather_cols': BINARY_WEATHER,
    },
    {
        'stage': 'T2_raw_plus_binary_weather',
        'weather_representation': 'raw_plus_binary',
        'weather_cols': RAW_WEATHER + BINARY_WEATHER,
    },
]


@dataclass
class PreparedData:
    feature_df: pd.DataFrame
    history_cols: list[str]
    calendar_cols: list[str]
    categorical_cols: list[str]
    raw_weather_cols: list[str]
    binary_weather_cols: list[str]


def mase(actual: pd.Series, pred: pd.Series, train_actual: pd.Series) -> float:
    naive_error = train_actual.diff().abs().dropna().mean()
    if pd.isna(naive_error) or naive_error == 0:
        return float('nan')
    return float((actual - pred).abs().mean() / naive_error)


def extended_metrics(actual: pd.Series, pred: np.ndarray, train_actual: pd.Series) -> dict[str, float]:
    metrics = regression_metrics(actual, pd.Series(pred, index=actual.index))
    metrics['r2'] = float(r2_score(actual, pred))
    metrics['mase'] = mase(actual, pd.Series(pred, index=actual.index), train_actual)
    metrics['bias'] = float(np.mean(pred - actual.to_numpy()))
    metrics['mean_error'] = metrics['bias']
    metrics['median_absolute_error'] = float(np.median(np.abs(pred - actual.to_numpy())))
    return metrics


def prepare_data(args: argparse.Namespace) -> PreparedData:
    demand = pd.read_csv(args.demand_input)
    if 'aoi_id' not in demand.columns:
        demand['aoi_id'] = 'all'
    demand['datetime'] = pd.to_datetime(demand['datetime'])
    freq_alias = (
        f'{args.freq_minutes}min'
        if args.freq_minutes < 1440
        else ('D' if args.freq_minutes == 1440 else '7D')
    )
    dense = expand_dense_grid(
        demand[['city', 'region_id', 'aoi_id', 'datetime', 'order_count']],
        freq=freq_alias,
    )

    # Import locally to avoid duplicating the feature-engineering logic.
    from train_calendar_weather_ablation import add_history_features

    feature_df = add_history_features(
        dense,
        args.freq_minutes,
        parse_minutes_list(args.lag_minutes) or [],
        parse_minutes_list(args.rolling_minutes) or [],
    )
    feature_df = add_calendar_features(feature_df, args.freq_minutes)
    feature_df['weather_bucket'] = demand_bucket(feature_df['datetime'], args.freq_minutes)

    weather = pd.read_csv(args.weather_input)
    weather['datetime'] = pd.to_datetime(weather['datetime'])
    weather_agg = aggregate_weather_to_freq(weather, args.freq_minutes)
    feature_df = feature_df.merge(weather_agg, on=['city', 'weather_bucket'], how='left')
    feature_df = feature_df.drop(columns=['weather_bucket'])

    history_cols = [
        c for c in feature_df.columns if c.startswith('lag_') or c.startswith('rolling_mean_')
    ]
    calendar_cols = calendar_feature_cols(args.calendar_level)
    categorical_cols = ['city', 'region_id', 'aoi_id']
    required_cols = history_cols + RAW_WEATHER + BINARY_WEATHER
    feature_df = feature_df.dropna(subset=required_cols).reset_index(drop=True)
    return PreparedData(
        feature_df=feature_df,
        history_cols=history_cols,
        calendar_cols=calendar_cols,
        categorical_cols=categorical_cols,
        raw_weather_cols=RAW_WEATHER,
        binary_weather_cols=BINARY_WEATHER,
    )


def parse_models(raw: str) -> list[str]:
    models = [part.strip().lower() for part in raw.split(',') if part.strip()]
    valid = {'xgboost', 'hist_gradient_boosting', 'random_forest', 'tabnet'}
    unknown = sorted(set(models) - valid)
    if unknown:
        raise ValueError(f'Unknown model(s): {unknown}. Valid models: {sorted(valid)}')
    return models


def encode_split(
    train_df: pd.DataFrame,
    valid_df: pd.DataFrame,
    test_df: pd.DataFrame,
    feature_cols: list[str],
    categorical_cols: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    X_train = pd.get_dummies(train_df[feature_cols], columns=categorical_cols)
    X_valid = pd.get_dummies(valid_df[feature_cols], columns=categorical_cols)
    X_test = pd.get_dummies(test_df[feature_cols], columns=categorical_cols)
    X_valid = X_valid.reindex(columns=X_train.columns, fill_value=0)
    X_test = X_test.reindex(columns=X_train.columns, fill_value=0)
    return X_train, X_valid, X_test


def set_seed(seed: int) -> None:
    # https://knowing.tistory.com/26 방식: python/numpy/torch/cuda 시드 + cuDNN 결정적 모드
    random.seed(seed)
    np.random.seed(seed)
    if torch is not None:
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


def make_tabnet(seed: int, device_name: str) -> TabNetRegressor:
    if TabNetRegressor is None:
        raise ModuleNotFoundError(
            'pytorch-tabnet and torch are required for --models tabnet. '
            'Install them with `python3 -m pip install torch pytorch-tabnet`.'
        )
    if torch is not None:
        torch.set_num_threads(max(1, int(os.environ.get('TABNET_NUM_THREADS', '1'))))
    return TabNetRegressor(
        seed=seed,
        n_d=16,
        n_a=16,
        n_steps=4,
        gamma=1.3,
        lambda_sparse=1e-4,
        optimizer_params={'lr': 0.02},
        device_name=device_name,
        verbose=0,
    )


def fit_predict(
    model_name: str,
    seed: int,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_valid: pd.DataFrame,
    y_valid: pd.Series,
    X_test: pd.DataFrame,
    args: argparse.Namespace,
) -> tuple[object, np.ndarray, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if model_name == 'tabnet':
        scaler = StandardScaler()
        X_train_scaled = pd.DataFrame(
            scaler.fit_transform(X_train), columns=X_train.columns, index=X_train.index
        )
        X_valid_scaled = pd.DataFrame(
            scaler.transform(X_valid), columns=X_valid.columns, index=X_valid.index
        )
        X_test_scaled = pd.DataFrame(
            scaler.transform(X_test), columns=X_test.columns, index=X_test.index
        )
        set_seed(seed)
        model = make_tabnet(seed, args.tabnet_device)
        model.fit(
            X_train_scaled.to_numpy(dtype=np.float32),
            y_train.to_numpy(dtype=np.float32).reshape(-1, 1),
            eval_set=[
                (
                    X_valid_scaled.to_numpy(dtype=np.float32),
                    y_valid.to_numpy(dtype=np.float32).reshape(-1, 1),
                )
            ],
            max_epochs=args.tabnet_max_epochs,
            patience=args.tabnet_patience,
            batch_size=args.tabnet_batch_size,
            virtual_batch_size=args.tabnet_virtual_batch_size,
            num_workers=0,
            drop_last=False,
        )
        pred = model.predict(X_test_scaled.to_numpy(dtype=np.float32)).reshape(-1)
        return model, pred, X_train_scaled, X_valid_scaled, X_test_scaled

    model = make_model(model_name)
    if hasattr(model, 'set_params'):
        try:
            model.set_params(random_state=seed)
        except ValueError:
            pass
    if model_name == 'xgboost':
        model.fit(X_train, y_train, eval_set=[(X_valid, y_valid)], verbose=False)
    else:
        model.fit(X_train, y_train)
    pred = model.predict(X_test)
    return model, np.asarray(pred), X_train, X_valid, X_test


def canonical_feature(encoded_col: str, original_cols: list[str]) -> str:
    if encoded_col in original_cols:
        return encoded_col
    for col in original_cols:
        if encoded_col.startswith(f'{col}_'):
            return col
    return encoded_col


def feature_group(feature: str, prepared: PreparedData) -> str:
    if feature in prepared.raw_weather_cols:
        return 'raw_numeric_weather'
    if feature in prepared.binary_weather_cols:
        return 'binary_weather'
    if feature in prepared.history_cols:
        return 'history'
    if feature in prepared.calendar_cols:
        return 'calendar'
    if feature in prepared.categorical_cols or any(feature.startswith(f'{c}_') for c in prepared.categorical_cols):
        return 'categorical_id'
    return 'other'


def intrinsic_importance(
    model: object,
    X_columns: list[str],
    original_feature_cols: list[str],
    prepared: PreparedData,
) -> pd.DataFrame:
    values = None
    if hasattr(model, 'feature_importances_'):
        values = np.asarray(model.feature_importances_, dtype=float)
    if values is None or len(values) != len(X_columns):
        return pd.DataFrame()
    rows = []
    for encoded, value in zip(X_columns, values):
        feature = canonical_feature(encoded, original_feature_cols)
        rows.append(
            {
                'feature': feature,
                'encoded_feature': encoded,
                'group': feature_group(feature, prepared),
                'importance': float(value),
            }
        )
    df = pd.DataFrame(rows)
    return df.groupby(['feature', 'group'], as_index=False)['importance'].sum()


def permutation_rows(
    model: object,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    original_feature_cols: list[str],
    prepared: PreparedData,
    seed: int,
    repeats: int,
) -> pd.DataFrame:
    result = permutation_importance(
        model,
        X_test,
        y_test,
        scoring='neg_mean_absolute_error',
        n_repeats=repeats,
        random_state=seed,
        n_jobs=1,
    )
    rows = []
    for encoded, mean_value, std_value in zip(
        X_test.columns,
        result.importances_mean,
        result.importances_std,
    ):
        feature = canonical_feature(encoded, original_feature_cols)
        rows.append(
            {
                'feature': feature,
                'encoded_feature': encoded,
                'group': feature_group(feature, prepared),
                'importance': float(mean_value),
                'importance_std': float(std_value),
            }
        )
    df = pd.DataFrame(rows)
    return df.groupby(['feature', 'group'], as_index=False).agg(
        importance=('importance', 'sum'),
        importance_std=('importance_std', 'mean'),
    )


def group_permutation_rows(
    model: object,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    base_pred: np.ndarray,
    original_feature_cols: list[str],
    prepared: PreparedData,
    seed: int,
    repeats: int,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base_mae = mean_absolute_error(y_test, base_pred)
    groups = {}
    for col in X_test.columns:
        feature = canonical_feature(col, original_feature_cols)
        groups.setdefault(feature_group(feature, prepared), []).append(col)

    # One row permutation per repeat, shared by all columns of a group and across groups,
    # keeps one-hot and correlated weather columns intact (joint group permutation).
    permutations = [rng.permutation(len(X_test)) for _ in range(repeats)]
    is_tabnet = TabNetRegressor is not None and isinstance(model, TabNetRegressor)
    rows = []
    for group, cols in groups.items():
        drops = []
        for indices in permutations:
            shuffled = X_test.copy()
            shuffled[cols] = X_test[cols].to_numpy()[indices]
            pred = model.predict(shuffled.to_numpy(dtype=np.float32) if is_tabnet else shuffled)
            if isinstance(pred, np.ndarray) and pred.ndim > 1:
                pred = pred.reshape(-1)
            drops.append(float(mean_absolute_error(y_test, pred) - base_mae))
        rows.append(
            {
                'group': group,
                'importance': float(np.mean(drops)),
                'importance_std': float(np.std(drops)),
                'column_count': len(cols),
            }
        )
    return pd.DataFrame(rows)


def plot_metric_bars(summary: pd.DataFrame, output: Path) -> None:
    metrics = ['mae', 'rmse', 'wape', 'smape', 'r2', 'mase']
    fig, axes = plt.subplots(2, 3, figsize=(17, 9))
    for ax, metric in zip(axes.ravel(), metrics):
        pivot = summary.pivot_table(
            index='weather_representation',
            columns='model',
            values=metric,
            aggfunc='mean',
        )
        pivot = pivot.reindex(['none', 'raw_numeric', 'binary', 'raw_plus_binary'])
        pivot.plot(kind='bar', ax=ax, width=0.78)
        ax.set_title(metric.upper())
        ax.set_xlabel('')
        ax.tick_params(axis='x', rotation=25)
        ax.grid(axis='y', alpha=0.25)
    fig.suptitle('Raw numeric weather vs binary weather performance', fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(output, format='svg')
    plt.close(fig)


def plot_importance(df: pd.DataFrame, output: Path, title: str, top_n: int) -> None:
    if df.empty:
        return
    plot_df = df.sort_values('importance', ascending=False).head(top_n).iloc[::-1]
    colors = plot_df['group'].map(
        {
            'binary_weather': '#2ca02c',
            'raw_numeric_weather': '#1f77b4',
            'history': '#7f7f7f',
            'calendar': '#9467bd',
            'categorical_id': '#ff7f0e',
        }
    ).fillna('#8c564b')
    height = max(5, 0.32 * len(plot_df) + 1.5)
    fig, ax = plt.subplots(figsize=(12, height))
    ax.barh(plot_df['feature'], plot_df['importance'], color=colors)
    ax.set_title(title)
    ax.set_xlabel('Importance')
    ax.grid(axis='x', alpha=0.25)
    fig.tight_layout()
    fig.savefig(output, format='svg')
    plt.close(fig)


def plot_group_importance(df: pd.DataFrame, output: Path) -> None:
    if df.empty:
        return
    plot_df = (
        df.groupby(['model', 'group'], as_index=False)['importance']
        .mean()
        .pivot(index='group', columns='model', values='importance')
        .fillna(0)
    )
    group_order = [
        'binary_weather',
        'raw_numeric_weather',
        'history',
        'calendar',
        'categorical_id',
        'other',
    ]
    plot_df = plot_df.reindex([g for g in group_order if g in plot_df.index])
    ax = plot_df.plot(kind='bar', figsize=(12, 6), width=0.78)
    ax.set_title('Group-level permutation importance')
    ax.set_xlabel('')
    ax.set_ylabel('MAE increase after group shuffle')
    ax.tick_params(axis='x', rotation=25)
    ax.grid(axis='y', alpha=0.25)
    fig = ax.get_figure()
    fig.tight_layout()
    fig.savefig(output, format='svg')
    plt.close(fig)


def plot_model_group_importance(df: pd.DataFrame, output: Path) -> None:
    if df.empty:
        return
    per_seed = df.groupby(['seed', 'model', 'group'], as_index=False)['importance'].sum()
    plot_df = (
        per_seed.groupby(['model', 'group'], as_index=False)['importance']
        .mean()
        .pivot(index='group', columns='model', values='importance')
        .fillna(0)
    )
    group_order = [
        'binary_weather',
        'raw_numeric_weather',
        'history',
        'calendar',
        'categorical_id',
        'other',
    ]
    plot_df = plot_df.reindex([g for g in group_order if g in plot_df.index])
    ax = plot_df.plot(kind='bar', figsize=(12, 6), width=0.78)
    ax.set_title('Model intrinsic group importance')
    ax.set_xlabel('')
    ax.set_ylabel('Summed normalized importance')
    ax.tick_params(axis='x', rotation=25)
    ax.grid(axis='y', alpha=0.25)
    fig = ax.get_figure()
    fig.tight_layout()
    fig.savefig(output, format='svg')
    plt.close(fig)


def markdown_table(df: pd.DataFrame) -> str:
    if df.empty:
        return '_No rows._'
    cols = list(df.columns)
    lines = [
        '| ' + ' | '.join(cols) + ' |',
        '| ' + ' | '.join(['---'] * len(cols)) + ' |',
    ]
    for _, row in df.iterrows():
        values = []
        for col in cols:
            value = row[col]
            if isinstance(value, float):
                values.append(f'{value:.6g}')
            else:
                values.append(str(value))
        lines.append('| ' + ' | '.join(values) + ' |')
    return '\n'.join(lines)


def build_hypothesis_tests(summary: pd.DataFrame) -> pd.DataFrame:
    rows = []
    metric_cols = ['mae', 'rmse', 'wape', 'smape', 'r2', 'mase']
    for (seed, model), group in summary.groupby(['seed', 'model']):
        by_rep = group.set_index('weather_representation')
        required = {'none', 'raw_numeric', 'binary', 'raw_plus_binary'}
        if not required.issubset(by_rep.index):
            continue
        row = {'seed': seed, 'model': model}
        for metric in metric_cols:
            row[f'binary_minus_raw_{metric}'] = (
                by_rep.loc['binary', metric] - by_rep.loc['raw_numeric', metric]
            )
            row[f'binary_minus_none_{metric}'] = (
                by_rep.loc['binary', metric] - by_rep.loc['none', metric]
            )
            row[f'raw_plus_binary_minus_binary_{metric}'] = (
                by_rep.loc['raw_plus_binary', metric] - by_rep.loc['binary', metric]
            )
        row['supports_binary_over_raw_mae'] = row['binary_minus_raw_mae'] < 0
        row['supports_binary_over_raw_wape'] = row['binary_minus_raw_wape'] < 0
        row['binary_adds_over_baseline_mae'] = row['binary_minus_none_mae'] < 0
        rows.append(row)
    return pd.DataFrame(rows)


def write_discussion(
    summary: pd.DataFrame,
    hypothesis_tests: pd.DataFrame,
    feature_importance: pd.DataFrame,
    group_importance: pd.DataFrame,
    output: Path,
    args: argparse.Namespace,
) -> None:
    metric_summary = summary.groupby('weather_representation', as_index=False).agg(
        mae=('mae', 'mean'),
        rmse=('rmse', 'mean'),
        wape=('wape', 'mean'),
        r2=('r2', 'mean'),
        mase=('mase', 'mean'),
    )
    best = metric_summary.sort_values(['mae', 'rmse']).iloc[0]
    binary = metric_summary[metric_summary['weather_representation'] == 'binary']
    raw = metric_summary[metric_summary['weather_representation'] == 'raw_numeric']

    lines = [
        '# Weather Binary Representation Hypothesis',
        '',
        '## Hypothesis',
        '',
        (
            'API 기반 날씨 변수의 원시 수치형 표현보다, 도메인 기준으로 이산화한 '
            '이진 날씨 파생 변수 표현이 배달 수요 예측에 더 효과적인지 검정합니다.'
        ),
        '',
        '## Pipeline',
        '',
        '1. 수요 테이블을 시간 순서 기준 train/validation/test로 분할합니다.',
        '2. history, calendar, categorical ID 변수를 공통 baseline으로 고정합니다.',
        '3. `none`, `raw_numeric`, `binary`, `raw_plus_binary` 표현을 같은 표본에서 비교합니다.',
        '4. 각 모델/seed별 회귀 성능 지표를 저장합니다.',
        '5. full weather 모델에서 feature 및 group permutation importance를 계산합니다.',
        '6. TabNet이 설치된 경우 `feature_importances_`를 같이 저장해 selection 근거로 사용합니다.',
        '',
        '## Configuration',
        '',
        f'- Demand input: `{args.demand_input}`',
        f'- Weather input: `{args.weather_input}`',
        f'- Frequency minutes: `{args.freq_minutes}`',
        f'- Calendar level: `{args.calendar_level}`',
        f'- Models: `{args.models}`',
        f'- Seeds: `{args.seeds}`',
        '',
        '## Metric Summary',
        '',
        markdown_table(metric_summary),
        '',
        '## Preliminary Interpretation',
        '',
        (
            f'- 평균 MAE 기준 최상 표현은 `{best["weather_representation"]}`입니다 '
            f'(MAE={best["mae"]:.4f}, RMSE={best["rmse"]:.4f}).'
        ),
    ]
    if not binary.empty and not raw.empty:
        binary_row = binary.iloc[0]
        raw_row = raw.iloc[0]
        delta = raw_row['mae'] - binary_row['mae']
        direction = '낮았습니다' if delta > 0 else '높았습니다'
        lines.append(
            (
                f'- `binary`의 평균 MAE는 `raw_numeric`보다 {abs(delta):.4f} {direction}. '
                '양수 차이는 이진 표현이 더 낮은 MAE를 냈다는 뜻입니다.'
            )
        )

    if not hypothesis_tests.empty:
        support_rate = hypothesis_tests['supports_binary_over_raw_mae'].mean() * 100
        baseline_gain_rate = hypothesis_tests['binary_adds_over_baseline_mae'].mean() * 100
        lines += [
            '',
            '## Hypothesis Test Deltas',
            '',
            (
                f'- 모델/seed 조합 중 `binary`가 `raw_numeric`보다 MAE가 낮은 비율은 '
                f'{support_rate:.1f}%입니다.'
            ),
            (
                f'- 모델/seed 조합 중 `binary`가 baseline보다 MAE가 낮은 비율은 '
                f'{baseline_gain_rate:.1f}%입니다.'
            ),
            '',
            markdown_table(hypothesis_tests),
        ]

    if not feature_importance.empty:
        model_group_by_seed = feature_importance.groupby(
            ['seed', 'model', 'group'],
            as_index=False,
        )['importance'].sum()
        model_group_summary = model_group_by_seed.groupby(
            ['model', 'group'],
            as_index=False,
        ).agg(
            importance_mean=('importance', 'mean'),
            importance_std=('importance', 'std'),
        )
        lines += [
            '',
            '## Model Intrinsic Importance',
            '',
            markdown_table(
                model_group_summary.sort_values(
                    ['model', 'importance_mean'],
                    ascending=[True, False],
                )
            ),
        ]
        tabnet_importance = feature_importance[feature_importance['model'].eq('tabnet')]
        if not tabnet_importance.empty:
            tabnet_group_by_seed = tabnet_importance.groupby(
                ['seed', 'group'],
                as_index=False,
            )['importance'].sum()
            tabnet_group = tabnet_group_by_seed.groupby('group', as_index=False).agg(
                importance_mean=('importance', 'mean'),
                importance_std=('importance', 'std'),
            )
            top_tabnet = tabnet_importance.groupby(['feature', 'group'], as_index=False).agg(
                importance_mean=('importance', 'mean'),
                importance_std=('importance', 'std'),
                selected_seeds=('seed', 'nunique'),
            )
            lines += [
                '',
                '## TabNet Feature Selection Evidence',
                '',
                (
                    'TabNet의 `feature_importances_`는 full weather stage '
                    '(`raw_plus_binary`)에서 계산했습니다. 이 값은 성능 비교와 별도로, '
                    'TabNet이 어떤 변수군을 선택적으로 사용했는지 보여주는 보조 근거입니다.'
                ),
                '',
                '### TabNet Group Importance',
                '',
                markdown_table(tabnet_group.sort_values('importance_mean', ascending=False)),
                '',
                '### Top TabNet Features',
                '',
                markdown_table(top_tabnet.sort_values('importance_mean', ascending=False).head(15)),
            ]

    if not group_importance.empty:
        group_summary = group_importance.groupby('group', as_index=False).agg(
            importance=('importance', 'mean'),
            importance_std=('importance_std', 'mean'),
        )
        lines += [
            '',
            '## Group Permutation Importance',
            '',
            markdown_table(group_summary.sort_values('importance', ascending=False)),
        ]

    lines += [
        '',
        '## Additional Evaluation Suggestions',
        '',
        '- Directional accuracy: 실제 증감 방향을 맞췄는지 확인합니다.',
        '- Peak-demand recall: 상위 10% 고수요 구간을 얼마나 잘 포착하는지 봅니다.',
        '- Calibration by demand bin: 저/중/고 수요 구간별 오차 편향을 확인합니다.',
        '- Stability index: seed 또는 split 반복에서 importance 순위가 얼마나 안정적인지 봅니다.',
        '- Group ablation delta: 변수군 제거 시 MAE/WAPE가 얼마나 악화되는지 별도 표로 제시합니다.',
        '- Operational cost metric: 과소예측과 과대예측 비용이 다르면 비대칭 손실을 적용합니다.',
        '',
        '## Caveats',
        '',
        (
            '- 이 결과는 인과 효과가 아니라 예측 표현력에 대한 근거입니다. '
            '날씨 API 변수의 threshold 정의, 도시별 기후 차이, 시간 aggregation 방식에 따라 '
            '결론이 달라질 수 있으므로 threshold sensitivity와 cross-seed 반복을 함께 제시해야 합니다.'
        ),
    ]
    output.write_text('\n'.join(lines), encoding='utf-8')


def run(args: argparse.Namespace) -> None:
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    prepared = prepare_data(args)
    models = parse_models(args.models)
    seeds = [int(seed) for seed in args.seeds.split(',') if seed.strip()]
    rows = []
    feature_importance_frames = []
    permutation_frames = []
    group_permutation_frames = []

    # 서버가 바뀌면 같은 seed도 결과가 달라지므로 실행 환경을 함께 기록
    env = {
        'host': platform.node(),
        'tabnet_num_threads': os.environ.get('TABNET_NUM_THREADS', '1'),
        'torch': getattr(torch, '__version__', None),
        'cuda_available': bool(torch is not None and torch.cuda.is_available()),
        'gpu': torch.cuda.get_device_name(0) if torch is not None and torch.cuda.is_available() else None,
    }
    (output_dir / 'RUN_CONFIG.json').write_text(
        json.dumps({**vars(args), 'environment': env}, indent=2, default=str),
        encoding='utf-8',
    )
    (output_dir / 'DATASET_CHECK.json').write_text(
        json.dumps(
            {
                'rows_after_common_sample': len(prepared.feature_df),
                'datetime_min': str(prepared.feature_df['datetime'].min()),
                'datetime_max': str(prepared.feature_df['datetime'].max()),
                'history_cols': prepared.history_cols,
                'calendar_cols': prepared.calendar_cols,
                'raw_weather_cols': prepared.raw_weather_cols,
                'binary_weather_cols': prepared.binary_weather_cols,
            },
            indent=2,
        ),
        encoding='utf-8',
    )

    for seed in seeds:
        for spec in HYPOTHESIS_STAGES:
            feature_cols = (
                prepared.history_cols
                + prepared.calendar_cols
                + prepared.categorical_cols
                + spec['weather_cols']
            )
            cols = feature_cols + ['datetime', 'order_count']
            run_df = prepared.feature_df[cols].copy()
            train_df, valid_df, test_df = split_by_time(
                run_df,
                args.train_ratio,
                args.valid_ratio,
                test_start=args.test_start,
                test_end=args.test_end,
            )
            X_train, X_valid, X_test = encode_split(
                train_df,
                valid_df,
                test_df,
                feature_cols,
                prepared.categorical_cols,
            )

            for model_name in models:
                print(
                    f'Fitting seed={seed} model={model_name} '
                    f'representation={spec["weather_representation"]} '
                    f'features={X_train.shape[1]}',
                    flush=True,
                )
                model, pred, X_fit, _, X_eval = fit_predict(
                    model_name,
                    seed,
                    X_train,
                    train_df['order_count'],
                    X_valid,
                    valid_df['order_count'],
                    X_test,
                    args,
                )
                metrics = extended_metrics(
                    test_df['order_count'],
                    pred,
                    train_df['order_count'],
                )
                rows.append(
                    {
                        'seed': seed,
                        'stage': spec['stage'],
                        'weather_representation': spec['weather_representation'],
                        'model': model_name,
                        **metrics,
                        'train_rows': len(train_df),
                        'valid_rows': len(valid_df),
                        'test_rows': len(test_df),
                        'feature_count': X_fit.shape[1],
                    }
                )

                if spec['weather_representation'] == 'raw_plus_binary':
                    intrinsic = intrinsic_importance(
                        model,
                        list(X_fit.columns),
                        feature_cols,
                        prepared,
                    )
                    if not intrinsic.empty:
                        intrinsic['seed'] = seed
                        intrinsic['model'] = model_name
                        feature_importance_frames.append(intrinsic)

                    if model_name != 'tabnet' and args.permutation_repeats > 0:
                        perm = permutation_rows(
                            model,
                            X_eval,
                            test_df['order_count'],
                            feature_cols,
                            prepared,
                            seed,
                            args.permutation_repeats,
                        )
                        perm['seed'] = seed
                        perm['model'] = model_name
                        permutation_frames.append(perm)

                    if args.group_permutation_repeats > 0:
                        group_perm = group_permutation_rows(
                            model,
                            X_eval,
                            test_df['order_count'],
                            pred,
                            feature_cols,
                            prepared,
                            seed,
                            args.group_permutation_repeats,
                        )
                        group_perm['seed'] = seed
                        group_perm['model'] = model_name
                        group_permutation_frames.append(group_perm)

    summary = pd.DataFrame(rows)
    summary.to_csv(output_dir / 'metrics_by_run.csv', index=False)
    hypothesis_tests = build_hypothesis_tests(summary)
    hypothesis_tests.to_csv(output_dir / 'hypothesis_tests.csv', index=False)
    summary.groupby(['weather_representation', 'model'], as_index=False).agg(
        mae_mean=('mae', 'mean'),
        mae_std=('mae', 'std'),
        rmse_mean=('rmse', 'mean'),
        wape_mean=('wape', 'mean'),
        smape_mean=('smape', 'mean'),
        r2_mean=('r2', 'mean'),
        mase_mean=('mase', 'mean'),
        bias_mean=('bias', 'mean'),
    ).to_csv(output_dir / 'metrics_summary.csv', index=False)

    feature_importance = (
        pd.concat(feature_importance_frames, ignore_index=True)
        if feature_importance_frames
        else pd.DataFrame()
    )
    permutation = (
        pd.concat(permutation_frames, ignore_index=True)
        if permutation_frames
        else pd.DataFrame()
    )
    group_permutation = (
        pd.concat(group_permutation_frames, ignore_index=True)
        if group_permutation_frames
        else pd.DataFrame()
    )
    feature_importance.to_csv(output_dir / 'model_feature_importance.csv', index=False)
    permutation.to_csv(output_dir / 'permutation_feature_importance.csv', index=False)
    group_permutation.to_csv(output_dir / 'group_permutation_importance.csv', index=False)
    if not feature_importance.empty:
        model_group_by_seed = feature_importance.groupby(
            ['seed', 'model', 'group'],
            as_index=False,
        )['importance'].sum()
        model_group_by_seed.groupby(['model', 'group'], as_index=False).agg(
            importance_mean=('importance', 'mean'),
            importance_std=('importance', 'std'),
        ).to_csv(
            output_dir / 'model_group_importance.csv',
            index=False,
        )

    if not args.skip_plots:
        plot_metric_bars(summary, output_dir / 'metrics_comparison.svg')
        if not feature_importance.empty:
            plot_importance(
                feature_importance.groupby(['feature', 'group'], as_index=False)[
                    'importance'
                ].mean(),
                output_dir / 'model_feature_importance_top.svg',
                'Model feature importance on raw + binary weather stage',
                args.top_n_features,
            )
            plot_model_group_importance(
                feature_importance,
                output_dir / 'model_group_importance.svg',
            )
        if not permutation.empty:
            plot_importance(
                permutation.groupby(['feature', 'group'], as_index=False)['importance'].mean(),
                output_dir / 'permutation_feature_importance_top.svg',
                'Permutation feature importance on raw + binary weather stage',
                args.top_n_features,
            )
        plot_group_importance(group_permutation, output_dir / 'group_permutation_importance.svg')
    write_discussion(
        summary,
        hypothesis_tests,
        feature_importance,
        group_permutation,
        output_dir / 'DISCUSSION.md',
        args,
    )
    print(f'Wrote weather binary hypothesis experiment to {output_dir}')


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Test whether binary weather features outperform raw numeric weather features.'
    )
    parser.add_argument('--demand-input', type=Path, default=Path('archive/demand_pickup_1d_no_aoi.csv'))
    parser.add_argument('--weather-input', type=Path, default=Path('archive/city_weather_hourly_features.csv'))
    parser.add_argument('--output-dir', type=Path, default=Path('archive/weather_binary_hypothesis'))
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
    parser.add_argument('--permutation-repeats', type=int, default=5)
    parser.add_argument('--group-permutation-repeats', type=int, default=10)
    parser.add_argument('--top-n-features', type=int, default=30)
    parser.add_argument('--skip-plots', action='store_true')
    parser.add_argument('--tabnet-max-epochs', type=int, default=80)
    parser.add_argument('--tabnet-patience', type=int, default=12)
    parser.add_argument('--tabnet-batch-size', type=int, default=1024)
    parser.add_argument('--tabnet-virtual-batch-size', type=int, default=128)
    parser.add_argument(
        '--tabnet-device',
        default=os.environ.get('TABNET_DEVICE', 'auto'),
        help='TabNet device_name passed to pytorch-tabnet: auto, cuda, or cpu.',
    )
    args = parser.parse_args()
    run(args)


if __name__ == '__main__':
    main()
