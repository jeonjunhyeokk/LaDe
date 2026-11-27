from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


RUN_DIR = Path('archive/weather_binary_hypothesis')
ASSET_DIR = RUN_DIR / 'ppt_assets'
OUTPUT = RUN_DIR / 'weather_binary_hypothesis_lab_meeting.pptx'
NOTES_OUTPUT = RUN_DIR / 'weather_binary_hypothesis_lab_meeting_notes.md'

INK = RGBColor(32, 36, 42)
MUTED = RGBColor(96, 104, 116)
GREEN = RGBColor(46, 125, 91)
BLUE = RGBColor(47, 107, 185)
RED = RGBColor(187, 74, 74)
GRID = RGBColor(221, 225, 230)
HEADER = RGBColor(242, 245, 248)


def set_run_font(run, size: int, bold: bool = False, color: RGBColor = INK) -> None:
    run.font.name = 'Arial'
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def set_text(shape, text: str, size: int = 20, bold: bool = False, color: RGBColor = INK) -> None:
    frame = shape.text_frame
    frame.clear()
    paragraph = frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = text
    set_run_font(run, size=size, bold=bold, color=color)


def add_title(slide, title: str, subtitle: str | None = None) -> None:
    title_box = slide.shapes.add_textbox(Inches(0.55), Inches(0.35), Inches(12.2), Inches(0.45))
    set_text(title_box, title, size=25, bold=True)
    if subtitle:
        subtitle_box = slide.shapes.add_textbox(
            Inches(0.58), Inches(0.84), Inches(12.0), Inches(0.35)
        )
        set_text(subtitle_box, subtitle, size=13, color=MUTED)


def add_footer(slide, page: int) -> None:
    box = slide.shapes.add_textbox(Inches(11.65), Inches(7.03), Inches(1.1), Inches(0.2))
    set_text(box, f'{page}', size=9, color=MUTED)


def add_bullets(
    slide,
    bullets: list[str],
    x: float,
    y: float,
    w: float,
    h: float,
    size: int = 18,
) -> None:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    for idx, bullet in enumerate(bullets):
        paragraph = frame.paragraphs[0] if idx == 0 else frame.add_paragraph()
        paragraph.text = bullet
        paragraph.level = 0
        paragraph.font.name = 'Arial'
        paragraph.font.size = Pt(size)
        paragraph.font.color.rgb = INK
        paragraph.space_after = Pt(8)


def add_metric_card(
    slide,
    label: str,
    value: str,
    caption: str,
    x: float,
    y: float,
    color: RGBColor = BLUE,
) -> None:
    shape = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(2.55), Inches(1.1))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(248, 250, 252)
    shape.line.color.rgb = GRID
    label_box = slide.shapes.add_textbox(Inches(x + 0.15), Inches(y + 0.12), Inches(2.25), Inches(0.22))
    set_text(label_box, label, size=10, bold=True, color=MUTED)
    value_box = slide.shapes.add_textbox(Inches(x + 0.15), Inches(y + 0.38), Inches(2.25), Inches(0.36))
    set_text(value_box, value, size=21, bold=True, color=color)
    caption_box = slide.shapes.add_textbox(Inches(x + 0.15), Inches(y + 0.78), Inches(2.25), Inches(0.22))
    set_text(caption_box, caption, size=9, color=MUTED)


def format_table_cell(cell, size: int = 9, bold: bool = False, color: RGBColor = INK) -> None:
    for paragraph in cell.text_frame.paragraphs:
        paragraph.alignment = PP_ALIGN.CENTER
        for run in paragraph.runs:
            set_run_font(run, size=size, bold=bold, color=color)


def add_table(slide, df: pd.DataFrame, x: float, y: float, w: float, h: float, font_size: int = 9) -> None:
    rows, cols = df.shape[0] + 1, df.shape[1]
    table = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h)).table
    for col_idx, col in enumerate(df.columns):
        cell = table.cell(0, col_idx)
        cell.text = str(col)
        cell.fill.solid()
        cell.fill.fore_color.rgb = HEADER
        format_table_cell(cell, size=font_size, bold=True)
    for row_idx, row in enumerate(df.itertuples(index=False), start=1):
        for col_idx, value in enumerate(row):
            cell = table.cell(row_idx, col_idx)
            cell.text = str(value)
            format_table_cell(cell, size=font_size)


def add_picture(slide, path: Path, x: float, y: float, w: float) -> None:
    if path.exists():
        slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))


def metric_summary_table() -> pd.DataFrame:
    df = pd.read_csv(RUN_DIR / 'metrics_summary.csv')
    out = df.pivot_table(
        index='weather_representation',
        values=['mae_mean', 'rmse_mean', 'wape_mean', 'r2_mean', 'mase_mean'],
        aggfunc='mean',
    ).reset_index()
    order = ['none', 'raw_numeric', 'binary', 'raw_plus_binary']
    out['order'] = out['weather_representation'].map({name: i for i, name in enumerate(order)})
    out = out.sort_values('order').drop(columns='order')
    out = out.rename(
        columns={
            'weather_representation': 'Representation',
            'mae_mean': 'MAE',
            'rmse_mean': 'RMSE',
            'wape_mean': 'WAPE',
            'r2_mean': 'R2',
            'mase_mean': 'MASE',
        }
    )
    for col in ['MAE', 'RMSE', 'WAPE', 'R2', 'MASE']:
        out[col] = out[col].map(lambda v: f'{v:.3f}')
    return out[['Representation', 'MAE', 'RMSE', 'WAPE', 'R2', 'MASE']]


def model_delta_table() -> pd.DataFrame:
    df = pd.read_csv(RUN_DIR / 'hypothesis_tests.csv')
    out = df.groupby('model', as_index=False).agg(
        delta_mae=('binary_minus_raw_mae', 'mean'),
        support_rate=('supports_binary_over_raw_mae', 'mean'),
        baseline_gain=('binary_adds_over_baseline_mae', 'mean'),
    )
    out = out.rename(
        columns={
            'model': 'Model',
            'delta_mae': 'Binary - Raw MAE',
            'support_rate': 'Binary < Raw',
            'baseline_gain': 'Binary < Baseline',
        }
    )
    out['Binary - Raw MAE'] = out['Binary - Raw MAE'].map(lambda v: f'{v:.3f}')
    out['Binary < Raw'] = out['Binary < Raw'].map(lambda v: f'{v * 100:.0f}%')
    out['Binary < Baseline'] = out['Binary < Baseline'].map(lambda v: f'{v * 100:.0f}%')
    return out


def tabnet_top_table() -> pd.DataFrame:
    df = pd.read_csv(RUN_DIR / 'model_feature_importance.csv')
    df = df[df['model'].eq('tabnet')]
    out = df.groupby(['feature', 'group'], as_index=False).agg(
        importance_mean=('importance', 'mean'),
        importance_std=('importance', 'std'),
        seeds=('seed', 'nunique'),
    )
    out = out.sort_values('importance_mean', ascending=False).head(10)
    out = out.rename(
        columns={
            'feature': 'Feature',
            'group': 'Group',
            'importance_mean': 'Mean',
            'importance_std': 'Std',
            'seeds': 'Seeds',
        }
    )
    out['Mean'] = out['Mean'].map(lambda v: f'{v:.4f}')
    out['Std'] = out['Std'].map(lambda v: f'{0 if pd.isna(v) else v:.4f}')
    return out


def create_metric_chart() -> Path:
    df = pd.read_csv(RUN_DIR / 'metrics_by_run.csv')
    grouped = df.groupby('weather_representation', as_index=False).agg(
        mae=('mae', 'mean'),
        wape=('wape', 'mean'),
    )
    order = ['none', 'raw_numeric', 'binary', 'raw_plus_binary']
    grouped['order'] = grouped['weather_representation'].map({name: i for i, name in enumerate(order)})
    grouped = grouped.sort_values('order')

    path = ASSET_DIR / 'metric_chart.png'
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    colors = ['#8b95a1', '#3f7fbf', '#2e7d5b', '#5d6470']
    axes[0].bar(grouped['weather_representation'], grouped['mae'], color=colors)
    axes[0].set_title('MAE by weather representation')
    axes[0].set_ylabel('MAE')
    axes[0].tick_params(axis='x', rotation=20)
    axes[0].grid(axis='y', alpha=0.25)
    axes[1].bar(grouped['weather_representation'], grouped['wape'], color=colors)
    axes[1].set_title('WAPE by weather representation')
    axes[1].set_ylabel('WAPE')
    axes[1].tick_params(axis='x', rotation=20)
    axes[1].grid(axis='y', alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def create_delta_chart() -> Path:
    df = pd.read_csv(RUN_DIR / 'hypothesis_tests.csv')
    df['label'] = df['model'] + '\nseed=' + df['seed'].astype(str)
    path = ASSET_DIR / 'binary_raw_delta_chart.png'
    fig, ax = plt.subplots(figsize=(11, 4.4))
    colors = ['#2e7d5b' if value < 0 else '#bb4a4a' for value in df['binary_minus_raw_mae']]
    ax.bar(df['label'], df['binary_minus_raw_mae'], color=colors)
    ax.axhline(0, color='black', linewidth=0.8)
    ax.set_title('Binary weather MAE delta vs raw numeric weather')
    ax.set_ylabel('Binary - Raw MAE')
    ax.tick_params(axis='x', rotation=55, labelsize=8)
    ax.grid(axis='y', alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def create_tabnet_group_chart() -> Path:
    df = pd.read_csv(RUN_DIR / 'model_group_importance.csv')
    df = df[df['model'].eq('tabnet')].sort_values('importance_mean', ascending=False)
    path = ASSET_DIR / 'tabnet_group_importance.png'
    fig, ax = plt.subplots(figsize=(9.8, 4.2))
    colors = ['#8b95a1', '#ff9f43', '#9467bd', '#2e7d5b', '#3f7fbf']
    ax.bar(df['group'], df['importance_mean'], yerr=df['importance_std'].fillna(0), color=colors[: len(df)])
    ax.set_title('TabNet group importance on raw + binary weather stage')
    ax.set_ylabel('Mean feature importance')
    ax.tick_params(axis='x', rotation=20)
    ax.grid(axis='y', alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def create_model_group_chart() -> Path:
    df = pd.read_csv(RUN_DIR / 'model_group_importance.csv')
    focus = df[df['group'].isin(['binary_weather', 'raw_numeric_weather'])].copy()
    pivot = focus.pivot(index='model', columns='group', values='importance_mean').fillna(0)
    pivot = pivot.reindex(['xgboost', 'random_forest', 'tabnet'])
    path = ASSET_DIR / 'weather_group_importance_by_model.png'
    ax = pivot.plot(kind='bar', figsize=(9.8, 4.2), color=['#2e7d5b', '#3f7fbf'])
    ax.set_title('Weather group importance by model')
    ax.set_ylabel('Mean intrinsic importance')
    ax.tick_params(axis='x', rotation=0)
    ax.grid(axis='y', alpha=0.25)
    fig = ax.get_figure()
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def create_assets() -> dict[str, Path]:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    return {
        'metric': create_metric_chart(),
        'delta': create_delta_chart(),
        'tabnet_group': create_tabnet_group_chart(),
        'model_group': create_model_group_chart(),
    }


def add_section_header(prs: Presentation, title: str, subtitle: str, page: int) -> int:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    box = slide.shapes.add_textbox(Inches(0.7), Inches(2.4), Inches(12.0), Inches(0.65))
    set_text(box, title, size=31, bold=True, color=GREEN)
    sub = slide.shapes.add_textbox(Inches(0.72), Inches(3.18), Inches(11.5), Inches(0.45))
    set_text(sub, subtitle, size=16, color=MUTED)
    add_footer(slide, page)
    return page + 1


def build_ppt() -> None:
    assets = create_assets()
    metrics = metric_summary_table()
    deltas = pd.read_csv(RUN_DIR / 'hypothesis_tests.csv')
    support_rate = deltas['supports_binary_over_raw_mae'].mean() * 100
    baseline_rate = deltas['binary_adds_over_baseline_mae'].mean() * 100
    binary_mae = float(metrics[metrics['Representation'].eq('binary')]['MAE'].iloc[0])
    raw_mae = float(metrics[metrics['Representation'].eq('raw_numeric')]['MAE'].iloc[0])
    none_mae = float(metrics[metrics['Representation'].eq('none')]['MAE'].iloc[0])
    tabnet_group = pd.read_csv(RUN_DIR / 'model_group_importance.csv')
    tabnet_group = tabnet_group[tabnet_group['model'].eq('tabnet')]
    tabnet_binary = float(tabnet_group[tabnet_group['group'].eq('binary_weather')]['importance_mean'].iloc[0])
    tabnet_raw = float(tabnet_group[tabnet_group['group'].eq('raw_numeric_weather')]['importance_mean'].iloc[0])

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    page = 1

    slide = prs.slides.add_slide(blank)
    title = slide.shapes.add_textbox(Inches(0.65), Inches(1.7), Inches(12.0), Inches(0.75))
    set_text(title, 'Weather Binary Feature Hypothesis', size=34, bold=True, color=GREEN)
    subtitle = slide.shapes.add_textbox(Inches(0.68), Inches(2.58), Inches(11.8), Inches(0.5))
    set_text(
        subtitle,
        'API 날씨 원시 수치형 변수보다 이진 파생 변수가 배달 수요 예측에 더 유효한가',
        size=18,
        color=INK,
    )
    add_bullets(
        slide,
        [
            'LaDe pickup daily demand, 2020-05~2020-10',
            'XGBoost, RandomForest, HistGradientBoosting, TabNet',
            '3 seeds: 42, 7, 2024',
        ],
        0.72,
        3.55,
        11.5,
        1.35,
        size=16,
    )
    add_footer(slide, page)
    page += 1

    slide = prs.slides.add_slide(blank)
    add_title(slide, '오늘 발표의 핵심 메시지')
    add_metric_card(slide, 'Best representation', 'Binary', '평균 MAE 기준', 0.75, 1.35, GREEN)
    add_metric_card(slide, 'Binary MAE', f'{binary_mae:.3f}', '3 seeds x 4 models 평균', 3.55, 1.35, GREEN)
    add_metric_card(slide, 'Raw MAE', f'{raw_mae:.3f}', '원시 수치형 날씨', 6.35, 1.35, BLUE)
    add_metric_card(slide, 'Support rate', f'{support_rate:.0f}%', 'Binary < Raw 조합 비율', 9.15, 1.35, GREEN)
    add_bullets(
        slide,
        [
            '성능 비교에서는 binary weather가 raw numeric weather보다 더 안정적으로 낮은 오차를 보였습니다.',
            'TabNet selection에서도 binary weather 변수군 중요도가 raw numeric weather보다 높았습니다.',
            '다만 history와 지역 ID의 설명력이 훨씬 크므로, 주장은 “날씨 표현 방식”에 한정하는 것이 안전합니다.',
        ],
        0.85,
        3.1,
        11.9,
        2.3,
        size=18,
    )
    add_footer(slide, page)
    page += 1

    page = add_section_header(
        prs,
        '1. Research Question',
        '날씨 API 변수를 어떤 형태로 표현해야 예측 모델이 더 잘 사용하는가',
        page,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, '가설과 비교 대상')
    ladder = pd.DataFrame(
        [
            ['Baseline', 'history + calendar + city/region/aoi', '날씨 없이 기본 예측력 통제'],
            ['Raw numeric', 'temp, precip, humidity, wind, cloudcover', 'API 원시 수치형 표현'],
            ['Binary', 'is_rainy, is_heavy_rain, is_hot, is_humid, is_windy, is_cloudy', '도메인 threshold 표현'],
            ['Raw + Binary', 'raw numeric + binary weather', 'TabNet selection 확인용 full stage'],
        ],
        columns=['Stage', 'Feature set', 'Role'],
    )
    add_table(slide, ladder, 0.55, 1.35, 12.2, 3.25, font_size=9)
    add_bullets(
        slide,
        [
            '가설: 배달 수요는 날씨 수치의 미세 변화보다 특정 기상 상태의 발생 여부에 더 민감할 수 있습니다.',
            '검정 방식: 성능 비교, 모델별 delta, TabNet feature selection, group importance를 함께 봅니다.',
        ],
        0.78,
        5.05,
        11.8,
        1.15,
        size=16,
    )
    add_footer(slide, page)
    page += 1

    slide = prs.slides.add_slide(blank)
    add_title(slide, '실험 파이프라인', '데이터 누수를 피하기 위해 같은 표본과 시간 순서 split을 사용했습니다.')
    pipeline = pd.DataFrame(
        [
            ['1', 'Feature build', 'history, calendar, raw weather, binary weather 생성'],
            ['2', 'Time split', 'train 70%, validation 15%, test 15%'],
            ['3', 'Model panel', 'XGBoost, RF, HGB, TabNet을 동일 split에서 비교'],
            ['4', 'Evaluation', 'MAE, RMSE, WAPE, sMAPE, R2, MASE 저장'],
            ['5', 'Importance', 'full stage에서 feature/group importance 산출'],
            ['6', 'Archive', 'CSV, SVG, discussion markdown, PPT assets 저장'],
        ],
        columns=['Step', 'Component', 'Details'],
    )
    add_table(slide, pipeline, 0.65, 1.25, 12.0, 4.7, font_size=10)
    add_footer(slide, page)
    page += 1

    page = add_section_header(
        prs,
        '2. Main Results',
        '성능 비교에서는 binary representation이 raw numeric보다 우세했습니다.',
        page,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, '표현 방식별 회귀 성능', '3 seeds x 4 models 평균입니다. 낮을수록 좋습니다.')
    add_table(slide, metrics, 0.75, 1.12, 11.8, 2.0, font_size=10)
    add_picture(slide, assets['metric'], 1.15, 3.45, 10.9)
    add_footer(slide, page)
    page += 1

    slide = prs.slides.add_slide(blank)
    add_title(slide, 'Binary vs Raw Numeric: 모델/seed별 delta')
    add_picture(slide, assets['delta'], 0.7, 1.15, 12.0)
    add_bullets(
        slide,
        [
            f'12개 모델/seed 조합 중 {support_rate:.0f}%에서 binary가 raw numeric보다 낮은 MAE를 냈습니다.',
            f'baseline 대비 개선은 {baseline_rate:.0f}% 조합에서만 관측되어, 날씨 변수의 절대 기여는 제한적으로 해석해야 합니다.',
        ],
        0.85,
        6.05,
        11.8,
        0.8,
        size=14,
    )
    add_footer(slide, page)
    page += 1

    slide = prs.slides.add_slide(blank)
    add_title(slide, '모델별 평균 delta 요약')
    add_table(slide, model_delta_table(), 1.0, 1.25, 11.2, 2.2, font_size=11)
    add_bullets(
        slide,
        [
            'XGBoost와 RandomForest는 모든 seed에서 binary가 raw numeric보다 좋았습니다.',
            'TabNet은 3개 seed 중 2개에서 binary가 raw numeric보다 좋았습니다.',
            'HGB는 seed 7에서는 binary가 좋았지만, seed 42/2024에서는 raw numeric이 근소하게 좋았습니다.',
        ],
        0.9,
        4.1,
        11.6,
        1.8,
        size=16,
    )
    add_footer(slide, page)
    page += 1

    page = add_section_header(
        prs,
        '3. TabNet Selection Evidence',
        'TabNet의 full-stage feature importance로 어떤 날씨 표현이 선택되는지 확인했습니다.',
        page,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, 'TabNet 변수군 중요도', 'raw + binary weather stage에서 계산한 feature_importances_입니다.')
    add_metric_card(slide, 'Binary weather', f'{tabnet_binary:.4f}', 'TabNet group importance', 0.85, 1.25, GREEN)
    add_metric_card(slide, 'Raw numeric weather', f'{tabnet_raw:.4f}', 'TabNet group importance', 3.7, 1.25, BLUE)
    add_metric_card(slide, 'Ratio', f'{tabnet_binary / max(tabnet_raw, 1e-9):.1f}x', 'Binary / Raw', 6.55, 1.25, GREEN)
    add_picture(slide, assets['tabnet_group'], 1.35, 2.75, 10.6)
    add_footer(slide, page)
    page += 1

    slide = prs.slides.add_slide(blank)
    add_title(slide, 'TabNet Top Features')
    add_table(slide, tabnet_top_table(), 0.55, 1.1, 12.25, 4.45, font_size=9)
    add_bullets(
        slide,
        [
            '상위 feature는 history와 지역 ID가 주도합니다.',
            '날씨 변수 중에서는 is_heavy_rain, is_hot, is_windy가 raw numeric보다 더 자주 선택됐습니다.',
        ],
        0.85,
        6.0,
        11.8,
        0.75,
        size=14,
    )
    add_footer(slide, page)
    page += 1

    slide = prs.slides.add_slide(blank)
    add_title(slide, 'Weather Group Importance by Model')
    add_picture(slide, assets['model_group'], 1.35, 1.25, 10.6)
    add_bullets(
        slide,
        [
            'XGBoost와 TabNet에서는 binary weather importance가 raw numeric보다 큽니다.',
            'RandomForest에서는 raw numeric importance가 더 크지만 절대값은 매우 작습니다.',
        ],
        0.9,
        5.75,
        11.6,
        0.9,
        size=15,
    )
    add_footer(slide, page)
    page += 1

    page = add_section_header(
        prs,
        '4. Interpretation and Next Steps',
        '현재 결과는 가설을 지지하지만, 주장 범위를 명확히 제한해야 합니다.',
        page,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, '현재 해석')
    add_bullets(
        slide,
        [
            '주장 가능: API 날씨 변수는 원시 수치형보다 이진 파생 표현이 더 효과적인 경향을 보였습니다.',
            '성능 근거: binary가 평균 MAE, WAPE, MASE에서 raw numeric보다 좋았습니다.',
            'Selection 근거: TabNet에서 binary weather group importance가 raw numeric weather보다 높았습니다.',
            '제한점: history 변수의 importance가 압도적으로 커서, 날씨 변수는 보조 설명력으로 해석해야 합니다.',
            '주의: full raw+binary stage는 오히려 성능이 낮아져, 두 표현을 무조건 같이 넣는 것은 좋지 않았습니다.',
        ],
        0.85,
        1.35,
        11.8,
        4.2,
        size=18,
    )
    add_footer(slide, page)
    page += 1

    slide = prs.slides.add_slide(blank)
    add_title(slide, '추가 평가 지표 제안')
    evals = pd.DataFrame(
        [
            ['Peak-demand recall', '상위 10% 고수요 구간 포착률', '운영 관점에서 중요'],
            ['Directional accuracy', '전일/전주 대비 증감 방향 적중률', '수요 변화 감지력'],
            ['Demand-bin error', '저/중/고 수요 구간별 MAE/WAPE', '특정 구간 편향 확인'],
            ['Stability index', 'seed/split별 importance rank 안정성', '가설 재현성'],
            ['Asymmetric cost', '과소예측 비용을 더 크게 둔 손실', '라이더 부족 리스크 반영'],
        ],
        columns=['Metric', 'Definition', 'Why useful'],
    )
    add_table(slide, evals, 0.65, 1.25, 12.0, 3.75, font_size=10)
    add_footer(slide, page)
    page += 1

    slide = prs.slides.add_slide(blank)
    add_title(slide, '다음 진행 계획')
    add_bullets(
        slide,
        [
            '1. pickup뿐 아니라 delivery daily/weekly에도 같은 hypothesis pipeline을 적용합니다.',
            '2. 30분/1시간 horizon에서 binary weather 효과가 유지되는지 확인합니다.',
            '3. is_hot, is_humid, is_windy 등의 threshold sensitivity를 추가합니다.',
            '4. TabNet은 seed를 더 늘리거나 epoch/patience를 조정해 stability를 확인합니다.',
            '5. 최종 보고서에는 성능 비교 + TabNet selection + permutation/group ablation을 함께 제시합니다.',
        ],
        0.85,
        1.4,
        11.8,
        3.8,
        size=18,
    )
    add_footer(slide, page)

    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    paragraph.alignment = PP_ALIGN.LEFT

    prs.save(OUTPUT)
    write_notes()
    print(f'Wrote {OUTPUT}')
    print(f'Wrote {NOTES_OUTPUT}')


def write_notes() -> None:
    lines = [
        '# Weather Binary Feature Hypothesis Lab Meeting Notes',
        '',
        '## 발표 요지',
        '',
        '- 이번 실험의 질문은 날씨 API 변수를 raw numeric으로 넣는 것보다 binary threshold feature로 넣는 것이 더 좋은가입니다.',
        '- 3 seeds x 4 models 결과에서 binary가 raw numeric보다 평균 MAE가 낮았습니다.',
        '- TabNet selection에서도 binary weather group importance가 raw numeric weather보다 높았습니다.',
        '- 다만 history와 지역 ID가 예측을 지배하므로, 날씨 변수는 보조 설명력으로 해석합니다.',
        '',
        '## 말할 때 주의할 점',
        '',
        '- “날씨가 가장 중요하다”가 아니라 “날씨를 표현할 때 binary가 raw보다 더 유용했다”로 말합니다.',
        '- full raw+binary stage가 좋지 않았으므로, feature를 많이 넣는 것이 항상 좋은 것은 아니라는 점을 강조합니다.',
        '- TabNet 결과는 성능 근거가 아니라 selection/importance 보조 근거로 사용합니다.',
        '',
        '## 후속 실험',
        '',
        '- delivery, 30min/1h horizon 확장',
        '- threshold sensitivity',
        '- peak-demand recall, directional accuracy, demand-bin error 추가',
    ]
    NOTES_OUTPUT.write_text('\n'.join(lines), encoding='utf-8')


def main() -> None:
    build_ppt()


if __name__ == '__main__':
    main()
