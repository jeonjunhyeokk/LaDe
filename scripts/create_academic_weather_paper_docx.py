#!/usr/bin/env python3
"""Create the revised Korean academic manuscript as a DOCX file.

The repository does not depend on python-docx, so this script writes a compact
OOXML package directly. The manuscript is intentionally grounded in completed
experiments under archive/ and avoids claims about experiments that were not run.
"""

from __future__ import annotations

import html
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "lade_weather_representation_paper_academic_final_ko.docx"

FIGURES = [
    {
        "path": "archive/model_comparison_mae_wape_heatmap.png",
        "caption": (
            "Figure 1. Feature-stage and model comparison for pickup demand. "
            "The figure is used as a descriptive overview of the controlled "
            "weather-representation comparison."
        ),
        "cx": 5_850_000,
        "cy": 3_510_000,
    },
    {
        "path": "archive/weather_binary_hypothesis/ppt_assets/binary_raw_delta_chart.png",
        "caption": (
            "Figure 2. MAE difference between binary and raw numeric weather "
            "representations. Negative values indicate lower MAE for binary weather."
        ),
        "cx": 5_900_000,
        "cy": 2_360_000,
    },
    {
        "path": "archive/weather_binary_hypothesis/ppt_assets/weather_group_importance_by_model.png",
        "caption": (
            "Figure 3. Model-wise group importance for weather variables. "
            "The result positions weather as an incremental signal relative to demand history."
        ),
        "cx": 5_900_000,
        "cy": 2_530_000,
    },
    {
        "path": "archive/weather_binary_hypothesis/ppt_assets/tabnet_group_importance.png",
        "caption": (
            "Figure 4. TabNet group-level feature importance for pickup 1-day forecasting."
        ),
        "cx": 5_900_000,
        "cy": 2_530_000,
    },
]


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def run_text(text: str, bold: bool = False, italic: bool = False) -> str:
    props = [
        '<w:rFonts w:ascii="Malgun Gothic" w:hAnsi="Malgun Gothic" w:eastAsia="Malgun Gothic"/>',
        '<w:sz w:val="21"/>',
    ]
    if bold:
        props.append("<w:b/>")
    if italic:
        props.append("<w:i/>")
    return (
        "<w:r><w:rPr>"
        + "".join(props)
        + f'</w:rPr><w:t xml:space="preserve">{esc(text)}</w:t></w:r>'
    )


def paragraph(text: str = "", style: str | None = None, align: str | None = None) -> str:
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if align:
        ppr.append(f'<w:jc w:val="{align}"/>')
    ppr_xml = f"<w:pPr>{''.join(ppr)}</w:pPr>" if ppr else ""
    return f"<w:p>{ppr_xml}{run_text(text)}</w:p>"


def heading(text: str, level: int) -> str:
    return paragraph(text, f"Heading{level}")


def caption(text: str) -> str:
    return paragraph(text, "Caption", "center")


def page_break() -> str:
    return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'


def table(rows: list[list[object]], widths: list[int] | None = None) -> str:
    if widths is None:
        widths = [max(1200, 9000 // len(rows[0]))] * len(rows[0])
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    xml = [
        "<w:tbl>",
        "<w:tblPr>",
        '<w:tblStyle w:val="TableGrid"/>',
        '<w:tblW w:w="0" w:type="auto"/>',
        "</w:tblPr>",
        f"<w:tblGrid>{grid}</w:tblGrid>",
    ]
    for row_idx, row in enumerate(rows):
        xml.append("<w:tr>")
        for col_idx, cell in enumerate(row):
            fill = '<w:shd w:fill="EDEDED"/>' if row_idx == 0 else ""
            xml.append(
                "<w:tc>"
                f'<w:tcPr>{fill}<w:tcW w:w="{widths[col_idx]}" w:type="dxa"/></w:tcPr>'
                f"{paragraph(str(cell))}"
                "</w:tc>"
            )
        xml.append("</w:tr>")
    xml.append("</w:tbl>")
    return "".join(xml)


def image_block(rid: str, fig: dict[str, object]) -> str:
    cx = fig["cx"]
    cy = fig["cy"]
    drawing = f"""
<w:p>
  <w:pPr><w:jc w:val="center"/></w:pPr>
  <w:r>
    <w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0"
        xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
        <wp:extent cx="{cx}" cy="{cy}"/>
        <wp:effectExtent l="0" t="0" r="0" b="0"/>
        <wp:docPr id="{rid[3:]}" name="Picture {rid[3:]}"/>
        <wp:cNvGraphicFramePr>
          <a:graphicFrameLocks noChangeAspect="1"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>
        </wp:cNvGraphicFramePr>
        <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
              <pic:nvPicPr>
                <pic:cNvPr id="0" name="figure.png"/>
                <pic:cNvPicPr/>
              </pic:nvPicPr>
              <pic:blipFill>
                <a:blip r:embed="{rid}"
                  xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>
                <a:stretch><a:fillRect/></a:stretch>
              </pic:blipFill>
              <pic:spPr>
                <a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
              </pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>
  </w:r>
</w:p>
"""
    return drawing + caption(str(fig["caption"]))


def document_xml(body: str) -> str:
    sect = """
<w:sectPr>
  <w:pgSz w:w="11906" w:h="16838"/>
  <w:pgMar w:top="1440" w:right="1260" w:bottom="1440" w:left="1260"
    w:header="720" w:footer="720" w:gutter="0"/>
</w:sectPr>
"""
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
  xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:body>{body}{sect}</w:body>
</w:document>
"""


def styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:pPr><w:spacing w:after="160" w:line="276" w:lineRule="auto"/></w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Malgun Gothic" w:hAnsi="Malgun Gothic" w:eastAsia="Malgun Gothic"/>
      <w:sz w:val="21"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:jc w:val="center"/><w:spacing w:before="240" w:after="300"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="34"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="360" w:after="180"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="30"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="260" w:after="140"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="24"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Caption">
    <w:name w:val="caption"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="80" w:after="220"/></w:pPr>
    <w:rPr><w:i/><w:sz w:val="19"/></w:rPr>
  </w:style>
  <w:style w:type="table" w:styleId="TableGrid">
    <w:name w:val="Table Grid"/>
    <w:tblPr><w:tblBorders>
      <w:top w:val="single" w:sz="4" w:space="0" w:color="AAAAAA"/>
      <w:left w:val="single" w:sz="4" w:space="0" w:color="AAAAAA"/>
      <w:bottom w:val="single" w:sz="4" w:space="0" w:color="AAAAAA"/>
      <w:right w:val="single" w:sz="4" w:space="0" w:color="AAAAAA"/>
      <w:insideH w:val="single" w:sz="4" w:space="0" w:color="AAAAAA"/>
      <w:insideV w:val="single" w:sz="4" w:space="0" w:color="AAAAAA"/>
    </w:tblBorders></w:tblPr>
  </w:style>
</w:styles>
"""


def rels_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1"
    Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
    Target="word/document.xml"/>
</Relationships>
"""


def document_rels_xml() -> str:
    rels = [
        '<Relationship Id="rIdStyles" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
    ]
    for i in range(1, len(FIGURES) + 1):
        rels.append(
            f'<Relationship Id="rId{i}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
            f'Target="media/image{i}.png"/>'
        )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rels)
        + "</Relationships>"
    )


def content_types_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml"
    ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml"
    ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>
"""


def paper_body() -> str:
    p: list[str] = []

    p.append(paragraph("도시 물류 수요예측에서 날씨 표현 방식의 영향: LaDe Pickup 및 Delivery Demand에 대한 통제 실험", "Title"))
    p.append(paragraph("Revised academic manuscript", align="center"))
    p.append(page_break())

    p.append(heading("초록", 1))
    p.append(paragraph(
        "도시 물류 플랫폼의 수요예측은 지역별 처리 용량, 라이더 운영, 배차 및 재고 계획의 선행 조건이다. "
        "기존 연구는 날씨를 외생변수로 자주 사용해 왔지만, 동일한 예측 조건에서 연속형 날씨값과 운영 상태 기반 이진 날씨 표현을 직접 비교한 근거는 제한적이다. "
        "본 연구는 LaDe 데이터셋의 pickup demand와 delivery demand를 대상으로 30분, 1시간, 1일 예측 horizon에서 weather representation의 효과를 분석한다. "
        "비교 대상은 weather feature를 제외한 기준 조건, raw numeric weather, binary operational weather, raw-plus-binary weather이며, 모든 비교는 동일한 history, calendar, spatial categorical feature 조건에서 수행하였다. "
        "실험 결과, binary weather는 pickup 1-day forecasting에서 가장 일관된 성능 개선을 보였고, local threshold sensitivity에서도 두 tree-based 모델 모두 raw numeric weather 대비 낮은 MAE를 유지하였다. "
        "반면 delivery 1-day와 short-horizon forecasting에서는 효과가 작거나 모델 의존적으로 나타났다. "
        "Group permutation importance와 TabNet feature-selection evidence는 weather feature가 demand history와 spatial identifiers를 대체하는 주 신호가 아니라, 특정 조건에서 잔차를 줄이는 보조 예측 신호임을 보여준다. "
        "따라서 본 연구의 핵심 주장은 binary weather가 보편적으로 우월하다는 것이 아니라, pickup daily demand와 같이 상태 요약이 행동 조건을 압축할 수 있는 설정에서 raw numeric weather보다 더 적합한 data-centric representation이 될 수 있다는 점이다."
    ))
    p.append(paragraph("주요어: urban logistics, demand forecasting, weather representation, binary encoding, data-centric AI, TabNet, XGBoost"))

    p.append(heading("1. Introduction", 1))
    p.append(paragraph(
        "Last-mile logistics와 음식 배달 플랫폼에서 수요예측은 단순한 수치 예측 문제가 아니라 운영 의사결정의 입력 변수이다. "
        "수요를 과소예측하면 특정 지역에서 처리 용량 부족과 배송 지연이 발생하고, 과대예측하면 유휴 인력과 불필요한 대기 비용이 증가한다. "
        "이 문제는 시간대, 요일, 지역, 과거 수요의 반복성, 날씨와 같은 외생 조건이 동시에 작동한다는 점에서 전통적 단변량 시계열 예측보다 복잡하다. "
        "특히 pickup과 delivery는 모두 도시 물류 수요이지만 수요가 발생하는 행동 경로가 동일하지 않다. Pickup은 소비자의 이동 및 매장 접근 조건과 더 직접적으로 연결될 수 있는 반면, delivery는 소비자 주문 의사뿐 아니라 라이더 가용성, dispatch capacity, 플랫폼 운영 제약의 영향을 함께 받는다."
    ))
    p.append(paragraph(
        "날씨는 도시 수요예측에서 자연스럽게 고려되는 외생 정보이다. 그러나 핵심은 날씨를 추가할 것인가가 아니라, 날씨를 어떤 representation으로 모델에 제공할 것인가이다. "
        "Raw numeric weather는 기온, 강수량, 습도, 풍속, 운량의 수치 정보를 보존하지만, 모델이 수치 범위와 수요 변화 사이의 비선형 관계를 직접 학습해야 한다. "
        "반대로 binary operational weather는 비가 오는지, 고온인지, 습도가 높은지처럼 운영자가 해석 가능한 상태를 명시한다. "
        "이 방식은 세부 수치를 버리는 대신, 수요에 영향을 줄 수 있는 상태 변화를 더 직접적으로 제시한다. "
        "따라서 두 표현 중 하나가 항상 우월하다고 가정하기보다, 동일한 예측 조건에서 어느 설정에서 어떤 표현이 유리한지 검증하는 것이 필요하다."
    ))
    p.append(paragraph(
        "본 연구의 연구 공백은 세 가지이다. 첫째, weather-aware forecasting 연구는 외생변수 추가의 효과를 다루는 경우가 많지만, raw numeric weather와 binary operational encoding을 동일 표본, 동일 split, 동일 모델군에서 비교한 연구는 상대적으로 부족하다. "
        "둘째, pickup과 delivery는 작동 메커니즘이 다를 수 있음에도 하나의 도시 물류 수요로 묶여 해석되는 경우가 많다. "
        "셋째, 30분 및 1시간과 같은 short horizon에서는 demand history의 관성이 강할 수 있고, 1일 horizon에서는 일 단위 날씨 상태가 더 안정적인 예측 신호가 될 수 있으므로 horizon별 검증이 필요하다. "
        "본 연구는 이러한 공백을 해소하기 위해 weather representation을 통제 실험의 중심 변수로 설정한다."
    ))
    p.append(paragraph("본 연구는 다음 세 가지 연구 질문을 다룬다."))
    p.append(table([
        ["RQ", "Research question"],
        ["RQ1", "동일한 history, calendar, spatial feature 조건에서 binary operational weather는 raw numeric weather보다 낮은 예측 오차를 보이는가?"],
        ["RQ2", "Binary weather의 효과는 pickup/delivery target, 30분/1시간/1일 horizon, 그리고 인접 threshold 변화에 대해 안정적인가?"],
        ["RQ3", "Weather feature는 demand history 및 spatial categorical feature에 비해 어떤 수준의 예측 기여를 갖는가?"],
    ], [900, 8100]))
    p.append(paragraph(
        "본 연구의 기여는 다음과 같다. 첫째, 모델 구조 개선이 아니라 weather representation 자체를 조작 변수로 두어 data-centric feature design 관점에서 도시 물류 수요예측을 분석한다. "
        "둘째, pickup과 delivery, 그리고 30분, 1시간, 1일 horizon을 결합한 matrix 실험을 통해 특정 target 또는 horizon에 의존하는 효과를 분리한다. "
        "셋째, 성능 지표를 group permutation importance 및 TabNet feature selection과 함께 해석하여, weather feature가 전체 예측 구조 안에서 차지하는 위치를 과장 없이 규명한다."
    ))

    p.append(heading("2. Related Work", 1))
    p.append(paragraph(
        "도시 물류 및 교통 수요예측 연구는 과거 수요의 시간적 반복성과 지역 간 이질성을 핵심 신호로 다루어 왔다. "
        "LaDe는 산업 규모의 pickup 및 delivery event를 포함하는 공개 last-mile delivery 데이터셋으로, 물류 연구에서 현실적인 시공간 수요 구조를 검증할 수 있는 기반을 제공한다 [1]. "
        "교통 예측 분야에서는 DCRNN과 같은 spatio-temporal deep learning 모델이 공간 의존성과 시간 동학을 결합하여 예측 성능을 개선해 왔다 [2]. "
        "그러나 본 연구는 graph architecture 자체를 제안하지 않는다. 대신 강한 history 및 spatial signal이 존재하는 상황에서 외생 날씨 정보의 표현 방식이 예측 오차를 어떻게 변화시키는지에 집중한다."
    ))
    p.append(paragraph(
        "Weather-aware forecasting은 소비자 이동, 교통 수요, 공유 모빌리티, 소매 수요와 같은 영역에서 널리 연구되어 왔다. "
        "날씨 변수는 일반적으로 temperature, precipitation, humidity, wind speed와 같은 raw numeric covariates로 투입된다. "
        "이 접근은 관측 해상도를 보존한다는 장점이 있지만, 모델이 상태 전환점을 충분히 학습해야 하며 운영자가 해석하기 어려운 비선형 반응을 만들 수 있다. "
        "반면 본 연구의 binary operational encoding은 날씨를 행동 조건 또는 운영 상태로 재표현한다. "
        "이는 기존 연구가 다룬 외생변수 사용 여부의 문제가 아니라, 동일한 외생 정보를 어떤 형태로 구성할 것인가라는 representation-level 문제이다."
    ))
    p.append(paragraph(
        "Tabular forecasting에서 gradient boosting 계열 모델은 강한 baseline으로 널리 사용된다. "
        "XGBoost는 regularized tree boosting과 효율적 학습 알고리즘을 제공하며 [3], scikit-learn의 histogram-based gradient boosting은 tabular regression에서 실용적인 비교 모델로 활용된다 [4]. "
        "TabNet은 sequential attention 기반 feature selection을 통해 tabular data에서 예측과 해석을 동시에 제공할 수 있다 [5]. "
        "다만 feature importance나 attention-based selection은 인과 효과를 보장하지 않으므로, 본 연구에서는 성능 비교의 보조 해석 근거로만 사용한다. "
        "이러한 관점은 모델 중심 개선보다 데이터 구성과 representation 설계를 강조하는 data-centric AI의 문제의식과도 연결된다 [6]."
    ))

    p.append(heading("3. Experimental Design", 1))
    p.append(heading("3.1 Data and Prediction Tasks", 2))
    p.append(paragraph(
        "본 연구는 LaDe dataset에서 구축한 pickup 및 delivery demand table을 사용하였다. "
        "예측 target은 주어진 시간 단위에서 city-region 단위로 집계된 demand이며, 동일한 target construction과 temporal split 아래에서 feature representation만 달리하였다. "
        "실험 matrix는 target type과 horizon의 조합으로 구성된다: pickup 30분, pickup 1시간, pickup 1일, delivery 30분, delivery 1시간, delivery 1일. "
        "이 설계는 binary weather effect가 특정 수요 유형 또는 특정 예측 horizon에 국한되는지를 평가하기 위한 것이다."
    ))
    p.append(paragraph(
        "History feature는 동일 지역의 과거 demand lag와 rolling statistics를 포함한다. "
        "Calendar feature는 hour, day of week, month, weekend 및 holiday 관련 정보를 포함한다. "
        "Spatial categorical feature는 city와 region identifier를 포함한다. "
        "Weather feature는 동일한 시간 단위로 정렬된 temperature, precipitation, relative humidity, wind speed, cloud cover 기반 feature를 사용하였다. "
        "본 연구는 causality identification을 수행하지 않으며, 모든 결론은 predictive comparison에 한정된다."
    ))

    p.append(heading("3.2 Weather Representations and Models", 2))
    p.append(table([
        ["Representation", "Included weather features", "Interpretation"],
        ["none", "none", "History, calendar, spatial feature만 사용하는 learned baseline"],
        ["raw_numeric", "temperature, precipitation, humidity, wind speed, cloud cover", "관측값의 연속형 해상도를 보존하는 표현"],
        ["binary", "is_rainy, is_heavy_rain, is_hot, is_humid, is_windy, is_cloudy", "운영 상태를 0/1로 요약하는 표현"],
        ["raw_plus_binary", "raw_numeric + binary", "두 표현의 상호보완성을 확인하는 결합 표현"],
    ], [1700, 3900, 3400]))
    p.append(paragraph(
        "Baseline binary thresholds는 precipitation > 0, heavy rain >= 5 mm, temperature > 30 C, relative humidity >= 80%, wind speed >= 20 km/h, cloud cover >= 80%로 정의하였다. "
        "이 threshold들은 행동 변화의 인과적 경계가 아니라, 운영적으로 해석 가능한 상태를 구성하기 위한 feature construction rule이다. "
        "Primary evidence는 XGBoost와 histogram gradient boosting(HGB)을 사용하였다. "
        "TabNet은 pickup 1-day setting에서 15개 seed와 네 가지 representation을 비교하여 auxiliary evidence로 사용하였다."
    ))
    p.append(image_block("rId1", FIGURES[0]))

    p.append(heading("3.3 Evaluation and Interpretation Protocol", 2))
    p.append(paragraph(
        "평가 지표는 MAE와 WAPE를 중심으로 보고하고, RMSE, sMAPE, R2, MASE, bias는 보조 지표로 산출하였다. "
        "본 논문의 핵심 비교량은 binary_minus_raw_mae와 binary_minus_baseline_mae이다. "
        "binary_minus_raw_mae가 음수이면 동일 조건에서 binary weather가 raw numeric weather보다 낮은 MAE를 보였음을 의미한다. "
        "효과 해석은 세 단계로 수행하였다. 첫째, 동일 dataset-horizon 조합에서 binary-over-raw rate와 평균 delta를 확인한다. "
        "둘째, pickup/delivery 및 horizon 간 transferability를 평가한다. "
        "셋째, group permutation importance와 TabNet feature selection을 통해 weather feature가 주 신호인지 보조 신호인지 판단한다."
    ))
    p.append(paragraph(
        "Threshold sensitivity는 1-day horizon에서 수행하였다. "
        "검증 범위는 baseline threshold 주변의 local one-factor-at-a-time perturbation이며, heavy rain threshold는 3/5/8 mm, hot threshold는 28/30/32 C, humidity threshold는 75/80/85%, wind threshold는 15/20/25 km/h, cloud threshold는 70/80/90%로 구성하였다. "
        "총 11개 threshold setting을 pickup과 delivery 각각에 적용하였다. "
        "따라서 이 분석은 전체 threshold space의 global optimization이 아니라, baseline rule 주변에서 결론의 부호가 유지되는지를 평가하는 local robustness check이다."
    ))

    p.append(heading("4. Results", 1))
    p.append(heading("4.1 Dataset-Horizon Performance Matrix", 2))
    p.append(paragraph(
        "Table 2는 target type과 horizon별 binary weather의 성능 방향을 요약한다. "
        "Binary-over-raw rate는 동일 dataset-horizon에서 binary weather가 raw numeric weather보다 낮은 MAE를 보인 모델 비율이다. "
        "평균 delta가 음수이면 binary weather가 raw numeric weather보다 유리하고, 양수이면 raw numeric weather가 유리하다."
    ))
    p.append(table([
        ["Dataset", "Horizon", "Binary over raw", "Binary over baseline", "Mean binary - raw MAE", "Mean binary - baseline MAE"],
        ["delivery", "30 min", "100%", "50%", "-0.001182", "-0.000145"],
        ["delivery", "60 min", "100%", "50%", "-0.004038", "0.000443"],
        ["delivery", "1 day", "50%", "0%", "0.121482", "0.231999"],
        ["pickup", "30 min", "100%", "0%", "-0.000276", "0.002130"],
        ["pickup", "60 min", "0%", "0%", "0.011193", "0.006485"],
        ["pickup", "1 day", "100%", "50%", "-0.817113", "-0.089083"],
    ], [1200, 1200, 1500, 1600, 1900, 1900]))
    p.append(paragraph(
        "가장 강한 evidence는 pickup 1-day setting에서 나타났다. "
        "이 조건에서 binary-over-raw rate는 100%였고, 평균 MAE delta는 -0.817113으로 다른 조건보다 컸다. "
        "이는 pickup daily demand에서 상태 기반 날씨 표현이 raw numeric values보다 예측 오차를 더 잘 줄일 수 있음을 의미한다. "
        "반면 delivery 30분 및 60분에서는 binary-over-raw rate가 100%였지만 delta의 절대값이 각각 0.001182와 0.004038에 그쳐 실질적 효과 크기가 작다. "
        "Pickup 30분도 raw 대비 방향은 binary에 유리했지만 baseline 대비 개선은 없었다. "
        "Pickup 60분에서는 두 모델 모두 binary weather가 raw numeric weather보다 불리하였다. "
        "Delivery 1-day는 XGBoost에서는 binary가 raw를 이겼지만 HGB에서는 반대였고, 평균 delta도 양수였다. "
        "따라서 binary weather는 전체 조건에서 보편적으로 우월한 representation이 아니라, pickup daily demand에서 가장 설득력 있는 representation이다."
    ))
    p.append(image_block("rId2", FIGURES[1]))

    p.append(heading("4.2 Threshold Sensitivity", 2))
    p.append(paragraph(
        "Table 3은 1-day horizon에서 수행한 local threshold sensitivity 결과이다. "
        "Pickup에서는 두 모델 모두 11개 threshold setting 전체에서 binary weather가 raw numeric weather보다 낮은 MAE를 유지하였다. "
        "HGB의 평균 delta는 -0.354334, XGBoost의 평균 delta는 -1.384175였다. "
        "이 결과는 pickup daily setting에서 binary encoding의 우위가 단일 threshold 선택에만 의존하지 않음을 보여준다."
    ))
    p.append(table([
        ["Dataset", "Model", "Runs", "Binary over raw", "Mean delta MAE", "Best delta MAE", "Worst delta MAE"],
        ["pickup", "HGB", "11", "100%", "-0.354334", "-0.589096", "-0.196568"],
        ["pickup", "XGBoost", "11", "100%", "-1.384175", "-1.622474", "-1.063663"],
        ["delivery", "HGB", "11", "0%", "0.524773", "0.007159", "0.837993"],
        ["delivery", "XGBoost", "11", "100%", "-0.575264", "-1.050212", "-0.311979"],
    ], [1100, 1300, 900, 1400, 1500, 1500, 1500]))
    p.append(paragraph(
        "Delivery 1-day에서는 결과가 모델 의존적으로 나타났다. "
        "XGBoost는 11개 threshold setting 전체에서 binary weather가 raw numeric weather보다 낮은 MAE를 보였지만, HGB는 모든 setting에서 raw numeric weather가 더 낮은 MAE를 보였다. "
        "따라서 delivery daily demand에 대해서는 threshold robustness가 아니라 model-dependence가 핵심 결과이다. "
        "이 차이는 pickup에서 관찰된 binary weather effect가 delivery로 직접 일반화되지 않음을 강화한다. "
        "또한 본 sensitivity는 local perturbation이므로 threshold 전체 공간에서 최적 rule을 찾았다는 결론으로 확장해서는 안 된다."
    ))

    p.append(heading("4.3 Importance Evidence and TabNet Stability", 2))
    p.append(paragraph(
        "성능 차이만으로는 모델이 실제로 어떤 feature group에 의존했는지 판단하기 어렵다. "
        "이에 1-day horizon에 대해 group permutation importance를 산출하였다. "
        "Raw-plus-binary setting에서 group을 shuffle했을 때 MAE가 얼마나 증가하는지를 비교했으며, 값이 클수록 해당 group이 예측에 중요함을 의미한다."
    ))
    p.append(table([
        ["Dataset / Model", "Dominant groups", "Weather groups"],
        ["pickup / XGBoost", "history 197.95; categorical ID 2.50; calendar 1.51", "binary weather 0.204; raw weather -0.168"],
        ["pickup / HGB", "history 198.23; calendar 1.14; categorical ID 0.71", "binary weather -0.025; raw weather -0.378"],
        ["delivery / XGBoost", "history 92.65; categorical ID 0.39; calendar 0.22", "binary weather -0.273; raw weather -0.694"],
        ["delivery / HGB", "history 97.31; categorical ID 0.34", "binary weather -0.110; raw weather -0.496"],
    ], [1900, 4300, 2800]))
    p.append(paragraph(
        "두 target 모두에서 가장 큰 importance를 보인 group은 demand history였다. "
        "Pickup에서는 history importance가 약 198 수준, delivery에서는 90 이상으로 나타나 weather group보다 압도적으로 컸다. "
        "Weather importance는 작고 불안정했다. Pickup XGBoost에서 binary weather는 0.204의 양의 group importance를 보여 binary representation의 보조적 가치를 지지했지만, 다른 setting에서는 weather group이 일관된 양의 contribution을 보이지 않았다. "
        "따라서 weather representation의 효과는 지배적인 history 및 spatial signal을 대체하는 것이 아니라 잔차를 일부 보정하는 incremental signal로 해석해야 한다."
    ))
    p.append(image_block("rId3", FIGURES[2]))
    p.append(paragraph(
        "TabNet stability experiment는 pickup 1-day setting에서 15개 seed와 네 가지 representation을 비교하였다. "
        "평균 성능 기준으로 binary representation은 MAE 29.7696, WAPE 10.7430으로 가장 낮은 오차를 보였다. "
        "Raw numeric weather의 평균 MAE는 30.6216이었고, binary-minus-raw MAE의 평균 delta는 -0.8520이었다. "
        "그러나 binary가 raw를 이긴 seed 비율은 60.0%였고, seed별 best representation count는 none 5회, raw-plus-binary 5회, binary 3회, raw numeric 2회였다. "
        "즉 TabNet 평균 성능은 binary weather를 지지하지만 seed-level stability는 제한적이다."
    ))
    p.append(table([
        ["Representation", "MAE mean", "MAE std", "WAPE mean", "R2 mean"],
        ["binary", "29.769572", "2.429180", "10.742977", "0.948864"],
        ["none", "30.261604", "2.679014", "10.920536", "0.945731"],
        ["raw_numeric", "30.621592", "2.598823", "11.050446", "0.945506"],
        ["raw_plus_binary", "30.175383", "2.385433", "10.889422", "0.946799"],
    ], [2000, 1600, 1600, 1600, 1600]))
    p.append(table([
        ["Feature group", "TabNet importance mean"],
        ["categorical ID", "0.492427"],
        ["history", "0.437941"],
        ["calendar", "0.040023"],
        ["binary weather", "0.018683"],
        ["raw numeric weather", "0.010926"],
    ], [3500, 2500]))
    p.append(paragraph(
        "TabNet group importance에서도 categorical ID와 history가 대부분의 importance를 차지하였다. "
        "Binary weather의 평균 importance는 raw numeric weather보다 높았지만 절대 크기는 작았다. "
        "이는 tree-based importance 결과와 일관된다. Binary weather는 pickup daily demand에서 예측 성능을 개선할 수 있지만, 모델이 주로 의존하는 정보는 지역 식별자와 과거 수요이다."
    ))
    p.append(image_block("rId4", FIGURES[3]))

    p.append(heading("5. Discussion", 1))
    p.append(heading("5.1 Answers to the Research Questions", 2))
    p.append(table([
        ["RQ", "Answer"],
        ["RQ1", "Binary operational weather는 pickup 1-day에서 raw numeric weather보다 일관되게 낮은 MAE를 보였다. 그러나 delivery 1-day와 short horizon에서는 효과가 작거나 모델 의존적이므로 보편적 우월성은 확인되지 않았다."],
        ["RQ2", "Pickup 1-day의 binary advantage는 local threshold perturbation에 대해 안정적이었다. Delivery 1-day에서는 XGBoost와 HGB가 상반된 결과를 보여 target-level generalization은 제한적이다."],
        ["RQ3", "Weather feature는 history와 spatial categorical feature에 비해 훨씬 작은 contribution을 보였다. 따라서 weather는 primary demand signal이 아니라 incremental corrective signal이다."],
    ], [900, 8100]))
    p.append(paragraph(
        "Discussion의 핵심은 binary weather의 성능 개선을 과장하지 않는 것이다. "
        "Pickup daily에서 binary encoding이 유리했던 이유는 daily aggregation에서 세부 기상 수치보다 하루의 운영 상태가 소비자 이동 조건을 더 압축적으로 표현했기 때문으로 해석할 수 있다. "
        "예컨대 강수량의 작은 수치 차이보다 비가 왔는지 여부가 pickup 행동에는 더 직접적인 조건일 수 있다. "
        "또한 daily horizon에서는 short-term demand inertia가 상대적으로 완화되므로 날씨 상태가 history feature로 설명되지 않는 잔차에 더 잘 반영될 수 있다."
    ))
    p.append(paragraph(
        "반대로 delivery demand에서 결과가 혼재된 이유는 delivery가 소비자 수요와 플랫폼 운영 조건의 결합 결과이기 때문이다. "
        "비나 고온은 주문 의사에 영향을 줄 수 있지만 동시에 라이더 공급, 배차 지연, 플랫폼 capacity constraint에도 영향을 줄 수 있다. "
        "이 경우 날씨의 영향은 단순한 상태 변수로 직접 포착되기보다 운영 시스템 내부의 여러 경로로 흡수될 수 있다. "
        "실험에서 delivery short horizon의 binary-over-raw rate가 높았음에도 delta가 매우 작았던 것은, 짧은 horizon에서는 직전 수요와 시간대 패턴이 대부분의 변동을 설명하고 weather representation은 제한적인 보정만 수행했기 때문으로 해석된다."
    ))

    p.append(heading("5.2 Implications for Data-Centric Forecasting", 2))
    p.append(paragraph(
        "본 연구는 외생변수의 존재보다 representation choice가 중요할 수 있음을 보여준다. "
        "Raw numeric weather는 더 많은 정보를 보존하지만, 더 많은 정보가 항상 더 낮은 예측 오차로 이어지지는 않는다. "
        "상태 기반 binary encoding은 정보량을 줄이는 대신 모델이 학습해야 할 decision boundary를 단순화하고, 운영적으로 해석 가능한 feature를 제공한다. "
        "Pickup daily demand에서 이러한 단순화가 유리하게 작동한 반면, delivery와 short horizon에서는 동일한 단순화가 충분한 이득을 만들지 못했다. "
        "따라서 실무적으로는 weather feature를 사용할 때 raw numeric form을 기본값으로 고정하기보다, target type과 horizon에 따라 operational encoding을 함께 비교해야 한다."
    ))
    p.append(paragraph(
        "중요한 점은 weather feature의 상대적 크기이다. "
        "Group permutation과 TabNet selection 모두 demand history와 categorical ID가 지배적임을 보여준다. "
        "따라서 본 연구는 날씨가 도시 물류 수요를 지배한다는 주장을 하지 않는다. "
        "오히려 강한 temporal-spatial baseline 위에서 작은 외생 신호를 어떻게 표현해야 하는지에 대한 evidence를 제공한다. "
        "이 관점은 성능 개선의 크기와 적용 범위를 명확히 제한하기 때문에, 실제 운영 시스템에 feature를 통합할 때 과도한 기대를 줄이고 조건부 적용 전략을 설계하는 데 유용하다."
    ))

    p.append(heading("5.3 Limitations", 2))
    p.append(paragraph(
        "본 연구에는 네 가지 한계가 있다. 첫째, 결과는 predictive experiment이며 causal inference가 아니다. "
        "Binary weather가 낮은 MAE를 보였다고 해서 특정 날씨 상태가 수요 변화를 직접 유발했다는 결론은 성립하지 않는다. "
        "둘째, threshold sensitivity는 baseline 주변의 local one-factor-at-a-time perturbation에 한정되므로, 전체 threshold search 또는 도시별 adaptive threshold learning과 동일하지 않다. "
        "셋째, TabNet은 평균적으로 binary weather를 지지했지만 seed-level stability가 제한적이므로 주된 근거가 아니라 보조 근거로 해석해야 한다. "
        "넷째, LaDe dataset의 도시, 기간, 플랫폼 특성이 결과에 반영되어 있으므로 다른 국가, 플랫폼, 장기 기간으로 일반화하려면 독립 검증이 필요하다."
    ))

    p.append(heading("6. Conclusion", 1))
    p.append(paragraph(
        "본 연구는 도시 물류 수요예측에서 날씨 feature의 표현 방식이 예측 성능과 해석에 미치는 영향을 분석하였다. "
        "LaDe pickup 및 delivery demand를 대상으로 한 통제 실험에서 binary operational weather는 pickup 1-day forecasting에서 가장 안정적인 성능 개선을 보였다. "
        "Local threshold sensitivity도 pickup daily setting에서 binary-over-raw 결론을 지지하였다. "
        "그러나 delivery demand와 short-horizon forecasting에서는 효과가 작거나 모델 의존적으로 나타났으므로, binary weather를 보편적으로 우월한 representation으로 일반화할 수는 없다. "
        "Importance analysis와 TabNet evidence는 weather feature가 history 및 spatial identifiers를 대체하는 주 신호가 아니라 제한된 조건에서 예측 잔차를 줄이는 보조 신호임을 보여준다."
    ))
    p.append(paragraph(
        "후속 연구는 세 방향으로 확장될 수 있다. "
        "첫째, 도시별 또는 계절별 adaptive threshold를 학습하여 고정 operational rule의 한계를 줄일 수 있다. "
        "둘째, weather representation을 causal identification 또는 quasi-experimental design과 결합하여 예측 개선과 행동 효과를 분리할 필요가 있다. "
        "셋째, graph-based spatial models와 operational weather encoding을 결합하여 weather effect가 공간적으로 전파되는지 검증할 수 있다. "
        "이러한 확장은 본 연구가 제시한 조건부 결론, 즉 weather representation의 효과는 target type과 forecasting horizon에 의존한다는 관점을 더 엄밀하게 검증하는 방향이어야 한다."
    ))

    p.append(heading("Supplementary Materials", 1))
    p.append(paragraph(
        "방대한 run-level logs는 본문 또는 appendix에 포함하지 않는다. "
        "재현성 확인을 위한 요약 산출물은 repository의 다음 파일로 제공된다: "
        "archive/weather_binary_future_matrix_fast/overview.csv; "
        "archive/weather_threshold_sensitivity_pickup_1d_fast/threshold_sensitivity_overview.csv; "
        "archive/weather_threshold_sensitivity_delivery_1d_fast/threshold_sensitivity_overview.csv; "
        "archive/weather_binary_importance_pickup_1d_nontabnet/; "
        "archive/weather_binary_importance_delivery_1d_nontabnet/; "
        "archive/weather_binary_tabnet_stability_pickup_1440m/."
    ))

    p.append(heading("References", 1))
    refs = [
        "Wu, L., Wen, H., Hu, H., et al. (2023). LaDe: The First Comprehensive Last-mile Delivery Dataset from Industry. arXiv:2306.10675. URL: https://arxiv.org/abs/2306.10675",
        "Li, Y., Yu, R., Shahabi, C., and Liu, Y. (2018). Diffusion Convolutional Recurrent Neural Network: Data-Driven Traffic Forecasting. ICLR. URL: https://arxiv.org/abs/1707.01926",
        "Chen, T., and Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. Proceedings of KDD 2016, 785-794. DOI: 10.1145/2939672.2939785",
        "Pedregosa, F., Varoquaux, G., Gramfort, A., et al. (2011). Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, 12, 2825-2830. URL: https://jmlr.org/papers/v12/pedregosa11a.html",
        "Arik, S. O., and Pfister, T. (2021). TabNet: Attentive Interpretable Tabular Learning. Proceedings of the AAAI Conference on Artificial Intelligence, 35(8), 6679-6687. DOI: 10.1609/aaai.v35i8.16826",
        "Zha, D., Bhat, Z. P., Lai, K.-H., Yang, F., Jiang, Z., Zhong, S., and Hu, X. (2023). Data-centric Artificial Intelligence: A Survey. arXiv:2303.10158. URL: https://arxiv.org/abs/2303.10158",
        "Breiman, L. (2001). Random Forests. Machine Learning, 45, 5-32. DOI: 10.1023/A:1010933404324",
        "Friedman, J. H. (2001). Greedy Function Approximation: A Gradient Boosting Machine. The Annals of Statistics, 29(5), 1189-1232. DOI: 10.1214/aos/1013203451",
        "Fisher, A., Rudin, C., and Dominici, F. (2019). All Models are Wrong, but Many are Useful: Learning a Variable's Importance by Studying an Entire Class of Prediction Models Simultaneously. Journal of Machine Learning Research, 20(177), 1-81. URL: https://jmlr.org/papers/v20/18-760.html",
        "Hu, Y., Huang, Y., Liu, S., Qi, Y., and Bai, D. (2022). Exploring the Impact of Weather on Metro Demand Forecasting Using Machine Learning Method. arXiv:2210.13965. URL: https://arxiv.org/abs/2210.13965",
    ]
    for i, ref in enumerate(refs, start=1):
        p.append(paragraph(f"[{i}] {ref}"))

    return "".join(p)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml())
        zf.writestr("_rels/.rels", rels_xml())
        zf.writestr("word/document.xml", document_xml(paper_body()))
        zf.writestr("word/styles.xml", styles_xml())
        zf.writestr("word/_rels/document.xml.rels", document_rels_xml())
        for idx, fig in enumerate(FIGURES, start=1):
            src = ROOT / str(fig["path"])
            if not src.exists():
                raise FileNotFoundError(src)
            zf.write(src, f"word/media/image{idx}.png")
    print(OUT)


if __name__ == "__main__":
    main()
