from __future__ import annotations

from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


ARCHIVE = Path("archive")
OUTPUT = ARCHIVE / "t1_t2_calendar_weather_lab_meeting.pptx"
POWER_OUTPUT = ARCHIVE / "lade_power_exogenous_lab_meeting.pptx"


def set_text(box, text: str, size: int = 24, bold: bool = False) -> None:
    frame = box.text_frame
    frame.clear()
    paragraph = frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold


def add_title(slide, title: str, subtitle: str | None = None) -> None:
    title_box = slide.shapes.add_textbox(Inches(0.55), Inches(0.35), Inches(12.2), Inches(0.5))
    set_text(title_box, title, size=26, bold=True)
    if subtitle:
        subtitle_box = slide.shapes.add_textbox(
            Inches(0.58), Inches(0.86), Inches(12.0), Inches(0.35)
        )
        set_text(subtitle_box, subtitle, size=13)


def add_bullets(slide, bullets: list[str], x: float, y: float, w: float, h: float) -> None:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    for idx, bullet in enumerate(bullets):
        paragraph = frame.paragraphs[0] if idx == 0 else frame.add_paragraph()
        paragraph.text = bullet
        paragraph.level = 0
        paragraph.font.size = Pt(18)
        paragraph.space_after = Pt(8)


def add_table(slide, df: pd.DataFrame, x: float, y: float, w: float, h: float) -> None:
    rows, cols = df.shape[0] + 1, df.shape[1]
    table = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h)).table
    for col_idx, col in enumerate(df.columns):
        cell = table.cell(0, col_idx)
        cell.text = col
        cell.text_frame.paragraphs[0].runs[0].font.bold = True
        cell.text_frame.paragraphs[0].runs[0].font.size = Pt(10)
    for row_idx, row in enumerate(df.itertuples(index=False), start=1):
        for col_idx, value in enumerate(row):
            cell = table.cell(row_idx, col_idx)
            cell.text = str(value)
            cell.text_frame.paragraphs[0].runs[0].font.size = Pt(10)


def add_image(slide, path: Path, x: float, y: float, w: float) -> None:
    if path.exists():
        slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))


def metric_table() -> pd.DataFrame:
    overview = pd.read_csv(ARCHIVE / "t1_t2_calendar_weather_overview.csv")
    rows = []
    for interval in ["1d", "1w"]:
        group = overview[overview["interval"] == interval]
        t1 = group[group["stage"] == "T1_basic_calendar"].iloc[0]
        raw = group[group["stage"] == "T2_basic_calendar_weather_raw"].iloc[0]
        binary = group[group["stage"] == "T2_basic_calendar_weather_binary"].iloc[0]
        rows.append(
            {
                "Horizon": interval,
                "T1 MAE": f"{t1.mae:.2f}",
                "Raw 개선": f"{raw.mae_improve_vs_t1_basic_pct:.2f}%",
                "Binary 개선": f"{binary.mae_improve_vs_t1_basic_pct:.2f}%",
                "Binary WAPE": f"{binary.wape:.2f}",
            }
        )
    return pd.DataFrame(rows)


def best_model_table() -> pd.DataFrame:
    path = ARCHIVE / "model_comparison_best_table.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    df = df[["interval", "model", "best_stage", "mae", "rmse", "wape", "smape"]].copy()
    for col in ["mae", "rmse", "wape", "smape"]:
        df[col] = df[col].map(lambda value: f"{value:.2f}")
    df = df.rename(
        columns={
            "interval": "Horizon",
            "model": "Model",
            "best_stage": "Best stage",
            "mae": "MAE",
            "rmse": "RMSE",
            "wape": "WAPE",
            "smape": "sMAPE",
        }
    )
    return df


def power_weather_table() -> pd.DataFrame:
    path = ARCHIVE / "power_exogenous_ablation_overview.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    df = df[["interval", "model", "t2_weather_gain_vs_t1_mae_pct", "t3_ev_gain_vs_t2_mae_pct", "best_stage", "best_mae", "best_wape"]].copy()
    df = df.rename(
        columns={
            "interval": "Horizon",
            "model": "Model",
            "t2_weather_gain_vs_t1_mae_pct": "Weather 개선",
            "t3_ev_gain_vs_t2_mae_pct": "EV 추가 개선",
            "best_stage": "Best stage",
            "best_mae": "Best MAE",
            "best_wape": "Best WAPE",
        }
    )
    df["Weather 개선"] = df["Weather 개선"].map(lambda value: f"{value:.2f}%")
    df["EV 추가 개선"] = df["EV 추가 개선"].map(lambda value: f"{value:.2f}%")
    df["Best MAE"] = df["Best MAE"].map(lambda value: f"{value:.2f}")
    df["Best WAPE"] = df["Best WAPE"].map(lambda value: f"{value:.2f}")
    return df


def add_lade_section(prs: Presentation) -> None:
    blank = prs.slide_layouts[6]

    slide = prs.slides.add_slide(blank)
    add_title(slide, "LaDe 픽업 수요예측 외생변수 실험: T1/T2/T3")
    add_bullets(
        slide,
        [
            "목표는 calendar, weather, AQI의 추가 기여를 단계적으로 분리해 보는 것이다.",
            "핵심 결과는 raw weather보다 binary weather가 더 안정적이라는 점이다.",
            "Weather 효과는 단기보다 1일/1주 horizon에서 더 뚜렷하게 나타났다.",
        ],
        0.9,
        1.6,
        11.6,
        3.0,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, "실험 설계", "변수군을 하나씩 추가해 성능 변화를 비교했다.")
    ladder = pd.DataFrame(
        [
            ["T0", "수요 history만 사용", "기본 baseline"],
            ["T1-basic", "시간, 요일, 월, 주말", "기본 calendar 통제"],
            ["T1-official", "중국 공휴일, 대체근무일", "robustness block"],
            ["T2-raw", "T1-basic + 연속형 weather", "raw weather 검증"],
            ["T2-binary", "T1-basic + threshold weather", "핵심 weather 검증"],
            ["T2-all", "T1-basic + 전체 weather 변수군", "복잡도 점검"],
        ],
        columns=["단계", "변수 구성", "역할"],
    )
    add_table(slide, ladder, 0.65, 1.35, 12.0, 4.6)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "핵심 결과 요약", "개선율은 T1-basic 대비 값이다.")
    add_table(slide, metric_table(), 0.85, 1.3, 11.4, 1.7)
    add_bullets(
        slide,
        [
            "Binary weather는 1일에서 2.07%, 1주에서 12.19% MAE를 개선했다.",
            "두 horizon 모두 raw weather보다 binary weather의 개선폭이 컸다.",
            "따라서 T2의 메인 변수는 threshold 기반 weather로 두는 것이 타당하다.",
        ],
        0.9,
        3.5,
        11.4,
        2.1,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, "단계별 MAE 비교")
    add_image(slide, ARCHIVE / "t1_t2_pickup_mae_by_stage.png", 0.6, 1.15, 12.0)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "Raw Weather와 Binary Weather 비교")
    add_image(slide, ARCHIVE / "t1_t2_raw_vs_binary_weather_gain.png", 1.4, 1.2, 10.3)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "예측 horizon별 Weather 효과")
    add_image(slide, ARCHIVE / "t1_t2_weather_gain_by_horizon.png", 1.4, 1.2, 10.3)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "모델별 성능 비교", "MAE와 WAPE를 한눈에 비교했다. 낮을수록 좋은 성능이다.")
    add_image(slide, ARCHIVE / "model_comparison_mae_wape_heatmap.png", 0.55, 1.05, 12.1)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "모델별 최적 단계", "MAE, RMSE, WAPE, sMAPE 네 지표를 함께 비교한다.")
    table = best_model_table()
    if not table.empty:
        add_table(slide, table, 0.45, 1.1, 12.4, 4.7)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "모델별 Binary Weather 개선폭")
    add_image(slide, ARCHIVE / "model_comparison_binary_weather_gain.png", 0.9, 1.25, 11.3)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "T3 AQI 추가 실험 결과")
    add_bullets(
        slide,
        [
            "quotsoft hourly AQI를 LaDe 5개 도시와 2020-05~2020-10 기간에 맞춰 결합했다.",
            "T3는 T2-binary에 AQ raw, AQ binary, AQ all을 추가하는 방식으로 구성했다.",
            "대부분의 모델과 horizon에서 AQI는 T2-binary보다 성능을 높이지 못했다.",
            "특히 AQ all은 변수 수가 늘며 오히려 성능을 크게 악화시켰다.",
        ],
        0.85,
        1.4,
        11.8,
        3.6,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, "T3 AQI의 추가 기여")
    add_image(slide, ARCHIVE / "model_comparison_t3_aq_gain.png", 0.75, 1.15, 11.8)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "결과 해석")
    add_bullets(
        slide,
        [
            "단기 horizon은 직전 수요와 지역별 반복 패턴의 영향이 크다.",
            "1일/1주 집계에서는 weather에 따른 수요 변화가 더 뚜렷해진다.",
            "Binary weather는 미세한 수치 변화보다 의미 있는 기상 상태를 잘 포착한다.",
            "AQI는 weather 이후의 추가 설명력이 제한적이었다.",
            "공휴일 변수는 관측 사례가 적어 robustness 관점에서만 해석한다.",
        ],
        0.85,
        1.4,
        11.8,
        3.6,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, "다음 실험 계획")
    add_bullets(
        slide,
        [
            "30분/1시간 horizon까지 같은 T1/T2 ladder를 확장한다.",
            "XGBoost, RandomForest, HGB, naive baseline을 고정 모델 패널로 유지한다.",
            "공휴일 변수는 rolling-origin split으로 안정성을 다시 확인한다.",
            "T3는 AQI보다 mobility proxy가 더 유효한지 후속 검증한다.",
        ],
        0.85,
        1.4,
        11.8,
        3.6,
    )


def add_power_section(prs: Presentation) -> None:
    blank = prs.slide_layouts[6]

    slide = prs.slides.add_slide(blank)
    add_title(slide, "전력수요 데이터 추가 검증", "전력수요 데이터에서도 weather 효과가 horizon에 따라 달라지는지 확인했다.")
    add_bullets(
        slide,
        [
            "질문은 weather가 전력수요에서도 장기 horizon에서 더 큰 효과를 보이는가이다.",
            "데이터는 2020-01-01 01:00부터 2023-12-31 00:00까지 총 35,040시간이다.",
            "변수는 전력수요, EV 충전량, 기온, 습도, 지면온도, 공휴일, day type이다.",
            "실험은 T0 history → T1 calendar → T2 weather → T3 EV charging 순서로 진행했다.",
        ],
        0.85,
        1.35,
        11.8,
        3.8,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, "전력수요 실험 설계")
    ladder = pd.DataFrame(
        [
            ["T0", "과거 전력수요 lag/rolling", "전력수요 자체의 반복 패턴"],
            ["T1", "T0 + 시간, 요일, 월, 공휴일, 주말", "calendar 통제"],
            ["T2", "T1 + 기온, 습도, 지면온도, hot/cold/humid", "weather 효과 검증"],
            ["T3", "T2 + 급속/완속/총 충전량", "EV charging proxy 추가"],
        ],
        columns=["단계", "변수 구성", "해석"],
    )
    add_table(slide, ladder, 0.65, 1.35, 12.0, 3.6)
    add_bullets(
        slide,
        [
            "평가지표는 LaDe와 동일하게 MAE, RMSE, WAPE, sMAPE를 사용했다.",
            "모델은 HGB, XGBoost, RandomForest, naive lag baseline을 비교했다.",
        ],
        0.9,
        5.25,
        11.8,
        1.0,
    )

    slide = prs.slides.add_slide(blank)
    add_title(slide, "전력수요: 단계별 MAE")
    add_image(slide, ARCHIVE / "power_exogenous_stage_mae.png", 0.65, 1.15, 12.0)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "전력수요: Weather 개선폭")
    add_image(slide, ARCHIVE / "power_weather_gain_by_horizon_model.png", 0.65, 1.15, 12.0)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "전력수요: EV Charging 추가 기여")
    add_image(slide, ARCHIVE / "power_ev_gain_by_horizon_model.png", 0.65, 1.15, 12.0)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "전력수요 결과 요약", "전력수요에서도 weather 개선폭은 장기 horizon에서 더 커지는 경향을 보였다.")
    table = power_weather_table()
    if not table.empty:
        add_table(slide, table, 0.35, 1.05, 12.7, 4.8)

    slide = prs.slides.add_slide(blank)
    add_title(slide, "LaDe와 전력수요 실험의 공통 메시지")
    add_bullets(
        slide,
        [
            "두 데이터 모두 weather block은 유효한 외생변수로 확인됐다.",
            "LaDe에서는 binary weather가 1일/1주 pickup 예측에서 가장 안정적으로 작동했다.",
            "전력수요에서는 weather가 1시간에서도 강했지만, 상대 개선폭은 1주에서 가장 컸다.",
            "AQI와 EV charging은 효과가 불안정해 메인 변수군보다는 확장 실험으로 두는 것이 안전하다.",
        ],
        0.85,
        1.4,
        11.8,
        3.6,
    )


def align_all_text(prs: Presentation) -> None:
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    paragraph.alignment = PP_ALIGN.LEFT


def build_ppt(output: Path = OUTPUT, include_power: bool = False) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    add_lade_section(prs)
    if include_power:
        add_power_section(prs)
    align_all_text(prs)
    prs.save(output)
    print(f"Wrote {output}")


def build_power_ppt() -> None:
    build_ppt(output=POWER_OUTPUT, include_power=True)


def main() -> None:
    build_ppt()
    build_power_ppt()


if __name__ == "__main__":
    main()
