#!/usr/bin/env python3
"""Create a Korean Word draft for the LaDe weather-representation paper.

The script avoids third-party docx dependencies by writing the minimal OOXML
package directly. It is intentionally scoped to this draft document.
"""

from __future__ import annotations

import html
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "lade_weather_representation_paper_draft_ko.docx"


FIGURES = [
    {
        "path": "archive/model_comparison_mae_wape_heatmap.png",
        "caption": (
            "Figure 1. Pickup 1-day/1-week 모델 및 feature-stage 성능 비교. "
            "날씨 표현을 포함한 feature-stage별 MAE/WAPE 차이를 한눈에 보기 위해 "
            "Experimental Design과 Results 사이의 연결 그림으로 사용하였다."
        ),
        "cx": 5_800_000,
        "cy": 3_480_000,
    },
    {
        "path": "archive/weather_binary_hypothesis/ppt_assets/binary_raw_delta_chart.png",
        "caption": (
            "Figure 2. Binary weather와 raw numeric weather의 MAE 차이. "
            "음수는 binary weather가 raw numeric weather보다 낮은 MAE를 보였음을 의미하므로, "
            "representation 비교의 방향성을 시각적으로 제시하기 위해 사용하였다."
        ),
        "cx": 5_900_000,
        "cy": 2_360_000,
    },
    {
        "path": "archive/weather_binary_hypothesis/ppt_assets/weather_group_importance_by_model.png",
        "caption": (
            "Figure 3. 모델별 weather group importance 비교. "
            "weather feature가 주된 예측 신호가 아니라 보조적 신호라는 해석을 뒷받침하기 위해 "
            "importance 분석 절에 배치하였다."
        ),
        "cx": 5_900_000,
        "cy": 2_530_000,
    },
    {
        "path": "archive/weather_binary_hypothesis/ppt_assets/tabnet_group_importance.png",
        "caption": (
            "Figure 4. TabNet의 group-level feature importance. "
            "TabNet이 binary weather를 일부 선택하지만 history와 categorical ID에 더 크게 의존한다는 "
            "보조 근거를 제시하기 위해 사용하였다."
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
    ]
    if bold:
        props.append("<w:b/>")
    if italic:
        props.append("<w:i/>")
    return f"<w:r><w:rPr>{''.join(props)}</w:rPr><w:t xml:space=\"preserve\">{esc(text)}</w:t></w:r>"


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


def bullet(text: str) -> str:
    return paragraph("• " + text)


def page_break() -> str:
    return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'


def table(rows: list[list[object]]) -> str:
    grid = "".join('<w:gridCol w:w="2400"/>' for _ in rows[0])
    xml = [
        "<w:tbl>",
        "<w:tblPr>",
        '<w:tblStyle w:val="TableGrid"/>',
        '<w:tblW w:w="0" w:type="auto"/>',
        "</w:tblPr>",
        f"<w:tblGrid>{grid}</w:tblGrid>",
    ]
    for i, row in enumerate(rows):
        xml.append("<w:tr>")
        for cell in row:
            shade = '<w:shd w:fill="EDEDED"/>' if i == 0 else ""
            xml.append(
                "<w:tc>"
                f"<w:tcPr>{shade}<w:tcW w:w=\"2400\" w:type=\"dxa\"/></w:tcPr>"
                f"{paragraph(str(cell))}"
                "</w:tc>"
            )
        xml.append("</w:tr>")
    xml.append("</w:tbl>")
    return "".join(xml)


def image_block(rid: str, caption: str, cx: int, cy: int) -> str:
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
    return drawing + paragraph(caption, align="center")


def document_xml(body: str) -> str:
    sect = """
<w:sectPr>
  <w:pgSz w:w="11906" w:h="16838"/>
  <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"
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
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="360" w:after="180"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="32"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="260" w:after="140"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="26"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="200" w:after="120"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="23"/></w:rPr>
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
    for i, fig in enumerate(FIGURES, start=1):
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
    parts: list[str] = []
    parts.append(heading("도시 물류 수요예측에서 날씨 표현 방식의 영향 분석: LaDe Delivery/Pickup Demand를 중심으로", 1))
    parts.append(page_break())

    parts.append(heading("초록", 1))
    parts.append(paragraph(
        "도시 물류 수요예측에서 날씨 변수는 대표적인 외생 정보로 사용되어 왔지만, 그 정보가 어떤 표현 방식으로 모델에 투입되어야 하는지는 상대적으로 덜 논의되어 왔다. "
        "본 연구는 LaDe dataset을 대상으로 pickup demand와 delivery demand를 구분하고, 30분, 1시간, 1일 예측 horizon에서 raw numeric weather와 binary operational weather encoding의 예측 성능을 비교한다. "
        "분석의 초점은 날씨 변수를 추가하는 것 자체가 아니라, 동일한 수요 이력, calendar, spatial categorical feature 조건에서 날씨 표현 방식이 예측 오차를 어떻게 변화시키는지에 있다. "
        "실험 결과, binary weather encoding은 pickup 1-day demand forecasting에서 가장 일관된 개선을 보였으나, delivery demand와 short-horizon forecasting에서는 그 효과가 약하거나 모델 의존적으로 나타났다. "
        "Group permutation importance와 TabNet feature selection은 이러한 개선이 수요 이력이나 지역 식별자를 대체하는 강한 주 신호가 아니라, 지배적인 history 및 spatial signal 위에서 일부 오차를 보정하는 보조 신호에 가깝다는 점을 보여준다. "
        "따라서 본 연구는 binary weather representation을 보편적으로 우월한 방법으로 주장하기보다, 특정 수요 유형과 예측 horizon에서 유효할 수 있는 data-centric feature representation으로 해석한다. "
        "Threshold sensitivity analysis는 전체 threshold 조합 실험을 추가 수행한 뒤 robustness evidence로 반영한다."
    ))
    parts.append(paragraph("주요어: 도시 물류, 수요예측, 날씨 feature, binary encoding, data-centric AI, LaDe dataset"))

    parts.append(heading("1. Introduction", 1))
    parts.append(heading("1.1 연구 배경: 도시 물류 수요예측의 중요성", 2))
    parts.append(paragraph(
        "Last-mile logistics와 음식 배달 플랫폼에서 수요예측은 배차 계획, 라이더 운영, 지역별 capacity planning, 재고 및 처리량 관리와 직접 연결된다. "
        "예측 오차가 커질 경우 특정 지역에서는 공급 부족이 발생하고, 반대로 과대예측이 지속되면 유휴 자원과 운영 비용이 증가한다. "
        "도시 물류 수요는 시간대, 요일, 휴일, 지역, 과거 수요 패턴, 날씨 등 여러 요인의 영향을 동시에 받기 때문에 단순한 단변량 시계열 문제로 환원하기 어렵다. "
        "특히 pickup과 delivery는 모두 플랫폼 기반 수요이지만, 소비자의 이동 여부와 플랫폼의 배송 운영 제약이 개입하는 방식이 다르다. "
        "이러한 차이는 동일한 외생변수라도 target에 따라 서로 다른 예측 기여를 가질 수 있음을 시사한다."
    ))
    parts.append(heading("1.2 문제의식: Weather Feature를 어떻게 표현할 것인가", 2))
    parts.append(paragraph(
        "날씨 변수는 수요예측에서 자주 사용되는 외생변수이다. 일반적인 모델링에서는 기온, 강수량, 습도, 풍속, 운량과 같은 값을 연속형 수치 변수로 투입한다. "
        "이 방식은 관측된 정보의 세부 수치를 보존한다는 장점이 있지만, 모델이 어떤 수치 범위에서 행동 변화가 발생하는지를 스스로 학습해야 한다. "
        "반면 실제 운영 의사결정은 종종 ‘비가 오는가’, ‘매우 습한가’, ‘흐린가’처럼 상태 기반으로 이루어진다. "
        "Binary operational encoding은 이러한 상태를 명시적으로 제공함으로써 정보량 일부를 포기하는 대신 해석 가능성과 운영적 직관을 높인다. "
        "본 연구는 이 두 표현 방식의 우열을 사전에 가정하지 않고, 동일한 예측 조건에서 어느 표현이 어떤 상황에서 유리한지 실증적으로 비교한다."
    ))
    parts.append(heading("1.3 연구 공백", 2))
    parts.append(paragraph(
        "Weather-aware demand forecasting 연구는 날씨 변수를 외생 정보로 활용해 왔으나, raw numeric weather와 binary operational encoding을 동일한 표본, 동일한 split, 동일한 모델군에서 직접 비교한 연구는 제한적이다. "
        "또한 pickup과 delivery는 모두 도시 물류 수요에 속하지만, pickup은 소비자의 이동 의사결정과 더 직접적으로 연결될 수 있는 반면 delivery는 라이더 가용성, dispatch capacity, 플랫폼 운영 제약의 영향을 함께 받는다. "
        "따라서 pickup에서 유효한 날씨 표현 방식이 delivery에도 그대로 일반화되는지는 별도의 검증이 필요하다. "
        "마지막으로 날씨 효과는 예측 horizon에 따라 달라질 수 있다. Short horizon에서는 직전 수요의 관성이 강하게 작동할 수 있고, daily horizon에서는 하루 단위의 날씨 상태가 더 안정적인 설명력을 가질 수 있기 때문이다."
    ))
    parts.append(heading("1.4 Research Questions", 2))
    parts.append(paragraph(
        "이러한 문제의식에 따라 본 연구는 다음 여섯 가지 연구 질문을 설정한다."
    ))
    parts.append(table([
        ["RQ", "연구 질문"],
        ["RQ1", "Raw numeric weather보다 binary operational weather encoding이 수요예측 성능에 더 유리한가?"],
        ["RQ2", "Pickup demand에서 관찰된 binary weather effect는 delivery demand에도 일반화되는가?"],
        ["RQ3", "Binary weather effect는 30-minute, 1-hour, 1-day horizon에서 동일하게 유지되는가?"],
        ["RQ4", "Weather feature는 demand history와 region feature에 비해 어느 정도의 예측 기여를 갖는가?"],
        ["RQ5", "TabNet feature selection은 binary weather representation을 보조적으로 지지하는가?"],
        ["RQ6", "Binary threshold는 전체 조합 sensitivity analysis에서 안정적인 operational encoding으로 볼 수 있는가?"],
    ]))
    parts.append(paragraph(
        "이 중 RQ6은 전체 threshold 조합 실험을 완료한 뒤 최종적으로 답한다. 본문에서는 현재 확보된 성능 비교, importance evidence, TabNet stability evidence를 중심으로 RQ1부터 RQ5까지의 해석을 제시한다."
    ))
    parts.append(heading("1.5 연구 기여", 2))
    parts.append(paragraph(
        "본 연구의 기여는 세 가지로 요약된다. 첫째, 날씨 feature의 단순 추가 여부가 아니라 weather representation 자체를 비교함으로써 data-centric feature design의 관점에서 도시 물류 수요예측 문제를 다룬다. "
        "둘째, pickup과 delivery를 분리하고 30분, 1시간, 1일 horizon을 함께 비교하여 binary weather encoding의 효과가 특정 target과 horizon에 의존하는지 검토한다. "
        "셋째, 성능 지표만으로 결론을 내리지 않고 group permutation importance와 TabNet feature selection을 함께 제시하여 weather feature가 전체 예측 구조 안에서 어떤 위치를 차지하는지 해석한다."
    ))

    parts.append(heading("2. Related Work", 1))
    parts.append(heading("2.1 Urban Logistics Demand Forecasting", 2))
    parts.append(paragraph(
        "도시 물류 수요예측 연구는 지역별 수요, 시간대별 패턴, 요일성, 휴일 효과, 과거 수요 반복성을 설명하기 위해 통계적 시계열 모델, tree-based machine learning, deep learning, spatio-temporal model을 활용해 왔다. "
        "본 연구는 이러한 도시 물류 수요예측 흐름 안에서 모델 구조 자체보다 feature representation의 영향을 분석한다."
    ))
    parts.append(heading("2.2 Food Delivery and Pickup Demand Forecasting", 2))
    parts.append(paragraph(
        "Delivery demand는 소비자 주문 수요뿐 아니라 dispatch capacity, rider availability, platform constraint의 영향을 받을 수 있다. "
        "반면 pickup demand는 소비자의 매장 접근성, 외출 의사결정, 날씨에 따른 이동 부담과 더 직접적으로 연결될 가능성이 있다. "
        "따라서 두 target을 하나로 묶지 않고 별도로 비교하는 것이 연구 설계상 타당하다."
    ))
    parts.append(heading("2.3 Weather-Aware Demand Forecasting", 2))
    parts.append(paragraph(
        "기온, 강수량, 습도, 풍속, 운량은 소비자 행동과 운영 환경에 영향을 줄 수 있다. "
        "다만 기존 접근은 주로 raw numeric weather를 그대로 투입하는 방식에 집중되어 왔다. "
        "본 연구는 weather information을 operational state로 encoding했을 때 성능과 해석이 어떻게 달라지는지를 검토한다."
    ))
    parts.append(heading("2.4 Data-Centric AI and Feature Representation", 2))
    parts.append(paragraph(
        "Data-centric AI 관점은 모델 구조 개선뿐 아니라 데이터 구성, feature representation, label quality, distribution 관리가 성능에 영향을 준다고 본다. "
        "본 연구는 XGBoost, HGB, TabNet의 모델 우월성을 주장하지 않는다. "
        "동일한 모델 환경에서 weather feature를 어떻게 표현하는지가 예측 성능에 미치는 영향을 검증한다는 점에서 data-centric feature representation 연구에 가깝다."
    ))
    parts.append(heading("2.5 TabNet and Model Interpretation", 2))
    parts.append(paragraph(
        "TabNet은 tabular data에서 attentive feature selection을 수행하고 feature importance를 제공할 수 있다. "
        "그러나 seed sensitivity가 존재할 수 있으므로 본 연구에서는 primary proof가 아니라 auxiliary evidence로 활용한다. "
        "또한 permutation importance와 group permutation importance를 함께 사용하여 history, calendar, categorical ID, raw weather, binary weather의 상대적 기여를 group 단위로 확인한다."
    ))

    parts.append(heading("3. Methodological Background", 1))
    parts.append(heading("3.1 Demand Forecasting with Lag Features", 2))
    parts.append(paragraph(
        "수요예측에서 과거 수요는 가장 강한 predictive signal이다. 전일 동일 시점과 전주 동일 시점은 도시 물류 수요의 반복 패턴을 반영한다. "
        "본 연구의 1-day horizon에서는 lag_1440m와 lag_10080m가 핵심 history feature로 사용되며, short horizon에서는 직전 slot 및 day/week lag 계열 feature가 사용된다."
    ))
    parts.append(heading("3.2 Forecast Horizon", 2))
    parts.append(paragraph(
        "30-minute와 1-hour horizon은 직전 수요 흐름과 immediate dynamics의 영향을 크게 받을 수 있다. "
        "반면 1-day horizon은 하루 단위의 누적 상태와 운영 조건이 더 잘 반영될 수 있다. "
        "따라서 weather representation의 효과는 horizon에 따라 다르게 나타날 수 있다."
    ))
    parts.append(heading("3.3 Weather Representation", 2))
    parts.append(paragraph(
        "Raw numeric weather는 정보량을 보존하지만 모델이 임계적 상태 변화를 직접 학습해야 한다. "
        "Binary operational weather encoding은 일부 정보를 손실하지만 운영자가 해석 가능한 상태를 명시적으로 제공한다. "
        "본 연구는 둘 중 하나가 항상 우월하다고 가정하지 않고, dataset과 horizon 조건에 따라 어떤 representation이 더 효과적인지 검증한다."
    ))
    parts.append(heading("3.4 Binary Operational Encoding", 2))
    parts.append(paragraph(
        "Binary feature에는 is_rainy, is_heavy_rain, is_hot, is_humid, is_windy, is_cloudy가 포함된다. "
        "이 threshold는 행동 변화의 인과적 경계가 아니라 operational state를 요약하기 위한 feature construction 방식이다. "
        "예를 들어 is_hot은 30도 이상에서 수요가 반드시 변한다는 주장이 아니라, 고온 상태를 예측 모델에 명시적으로 제공하는 표현 방식이다."
    ))
    parts.append(heading("3.5 Threshold Sensitivity의 역할", 2))
    parts.append(paragraph(
        "Binary encoding은 threshold 선택에 따라 결과가 달라질 수 있으므로 robustness check가 필요하다. "
        "본 논문에서는 피드백을 반영하여 가능한 전체 threshold 조합을 실험한 뒤, pickup과 delivery에서 binary-over-raw 결론이 유지되는지 확인할 예정이다."
    ))

    parts.append(heading("4. Experimental Design", 1))
    parts.append(heading("4.1 Dataset Description", 2))
    parts.append(paragraph(
        "본 연구는 LaDe dataset을 사용하여 pickup demand와 delivery demand를 분리한다. "
        "도시, 지역, AOI 단위의 demand table을 구성하고, 예측 target은 주어진 시간 단위에서 관측되는 demand로 정의한다. "
        "Dataset이 특정 지역과 기간에 기반하기 때문에 결과의 외적 일반화에는 제한이 있다."
    ))
    parts.append(heading("4.2 Prediction Tasks", 2))
    parts.append(paragraph(
        "예측 task는 pickup 30-minute, pickup 1-hour, pickup 1-day, delivery 30-minute, delivery 1-hour, delivery 1-day의 matrix로 구성한다. "
        "이 설계는 binary weather effect가 특정 수요 유형이나 특정 horizon에 국한되는지 확인하기 위한 것이다."
    ))
    parts.append(heading("4.3 Feature Construction", 2))
    parts.append(paragraph(
        "Feature system은 history features, calendar and holiday features, categorical spatial features, weather features로 구성된다. "
        "History feature는 lag와 rolling demand 정보를 포함하고, calendar feature는 hour, dayofweek, month, weekend, holiday 관련 변수를 포함한다. "
        "Categorical spatial feature는 city, region_id, aoi_id를 포함하며, weather feature는 raw numeric weather와 binary operational weather로 나뉜다."
    ))
    parts.append(heading("4.4 Weather Representation Settings", 2))
    parts.append(table([
        ["Representation", "설명"],
        ["none", "weather feature 없이 history, calendar, categorical feature만 사용"],
        ["raw_numeric", "temperature, precipitation, humidity, wind, cloudcover 사용"],
        ["binary", "is_rainy, is_heavy_rain, is_hot, is_humid, is_windy, is_cloudy 사용"],
        ["raw_plus_binary", "raw numeric weather와 binary weather를 모두 사용"],
    ]))
    parts.append(paragraph(
        "raw_plus_binary 조건은 두 representation의 정보가 상호보완적인지 확인하기 위한 설정이다. "
        "모든 비교는 가능한 한 동일한 split과 동일한 sample condition 아래에서 수행한다."
    ))
    parts.append(heading("4.5 Models and Metrics", 2))
    parts.append(paragraph(
        "Primary non-TabNet evidence는 XGBoost와 HistGradientBoostingRegressor를 중심으로 제시한다. "
        "TabNet은 pickup 1-day에서 15개 seed를 사용한 stability experiment와 feature selection evidence로 활용한다. "
        "Random Forest는 일부 예비 실험에는 사용되었으나 full short-horizon matrix에서는 compute cost 때문에 제외한다. "
        "평가 지표는 MAE, RMSE, WAPE, SMAPE, R², MASE, Bias를 사용하며, 핵심 비교는 MAE와 WAPE를 중심으로 수행한다."
    ))
    parts.append(image_block("rId1", FIGURES[0]["caption"], FIGURES[0]["cx"], FIGURES[0]["cy"]))

    parts.append(heading("5. Results", 1))
    parts.append(heading("5.1 Overall Dataset-Horizon Matrix", 2))
    parts.append(paragraph(
        "Table 1은 pickup과 delivery를 30분, 1시간, 1일 horizon으로 나누어 binary weather encoding의 성능 방향을 요약한 것이다. "
        "표의 binary-over-raw rate는 동일한 dataset-horizon 조합에서 binary weather가 raw numeric weather보다 낮은 MAE를 보인 모델 비율을 의미한다. "
        "Mean binary minus raw MAE는 두 표현 방식의 평균 MAE 차이이며, 음수일수록 binary weather가 raw numeric weather보다 유리하다."
    ))
    parts.append(table([
        ["Dataset", "Horizon", "Binary over raw rate", "Binary over baseline rate", "Mean binary minus raw MAE", "Mean binary minus baseline MAE"],
        ["delivery", "30 min", "100%", "50%", "-0.001182", "-0.000145"],
        ["delivery", "60 min", "100%", "50%", "-0.004038", "0.000443"],
        ["delivery", "1 day", "50%", "0%", "0.121482", "0.231999"],
        ["pickup", "30 min", "100%", "0%", "-0.000276", "0.002130"],
        ["pickup", "60 min", "0%", "0%", "0.011193", "0.006485"],
        ["pickup", "1 day", "100%", "50%", "-0.817113", "-0.089083"],
    ]))
    parts.append(paragraph(
        "전체 matrix에서 가장 뚜렷한 패턴은 pickup 1-day에서 나타난다. 이 조건에서는 binary-over-raw rate가 100%였고, 평균 MAE 차이도 -0.817로 다른 조건에 비해 상대적으로 컸다. "
        "이는 pickup daily demand에서 raw numeric weather보다 상태 기반 binary weather가 예측 오차를 더 효과적으로 줄일 수 있음을 시사한다. "
        "반면 short horizon 결과는 보다 제한적으로 해석해야 한다. Delivery 30분과 60분에서는 binary-over-raw rate가 100%였으나 평균 MAE 차이는 각각 -0.001182, -0.004038에 그쳐 실질적 효과 크기는 작았다. "
        "Pickup 30분에서도 방향은 binary에 유리했지만 baseline 대비 개선은 확인되지 않았다. 특히 pickup 60분에서는 binary weather가 raw numeric weather보다 불리하게 나타나, binary representation이 모든 short-horizon 조건에서 안정적으로 작동한다고 보기는 어렵다. "
        "Delivery 1-day의 경우 binary-over-raw rate가 50%에 머물렀고 평균 delta도 양수였으므로, pickup daily에서의 결과가 delivery daily로 직접 일반화되지는 않는다."
    ))
    parts.append(image_block("rId2", FIGURES[1]["caption"], FIGURES[1]["cx"], FIGURES[1]["cy"]))

    parts.append(heading("5.2 Pickup versus Delivery Generalization", 2))
    parts.append(paragraph(
        "Pickup과 delivery의 차이는 본 연구에서 가장 중요한 해석 지점 중 하나이다. Pickup demand는 소비자가 매장에 접근하거나 외출을 결정하는 과정과 더 직접적으로 연결될 수 있다. "
        "따라서 비, 습도, 흐림, 고온과 같은 상태 정보는 세부 수치보다 행동 조건을 더 잘 요약할 가능성이 있다. "
        "반면 delivery demand는 소비자 주문 의사뿐 아니라 라이더 공급, dispatch capacity, 배송 지연, 플랫폼 운영 정책의 영향을 함께 받는다. "
        "이러한 운영 요인은 날씨의 직접 효과를 완화하거나 다른 경로로 흡수할 수 있다. "
        "실험 결과가 pickup daily에서 강하고 delivery daily에서 혼재된 것은, binary weather encoding의 효과가 수요 유형의 작동 메커니즘에 따라 달라질 수 있음을 보여준다."
    ))
    parts.append(heading("5.3 Horizon-Specific Behavior", 2))
    parts.append(paragraph(
        "Horizon별 비교에서도 binary weather의 효과는 균일하지 않았다. 30분과 1시간 예측에서는 직전 수요 흐름, 시간대별 반복성, 지역별 단기 변동이 강하게 작동할 가능성이 높다. "
        "이 경우 날씨 상태는 이미 lag feature나 calendar feature가 설명하지 못한 잔차를 일부 보정하는 정도로만 작동할 수 있다. "
        "반면 1-day horizon에서는 하루 단위의 날씨 상태가 소비자의 이동 또는 주문 패턴과 더 안정적으로 대응될 수 있다. "
        "Pickup 1-day에서 binary weather의 개선 폭이 가장 컸다는 결과는 이러한 해석과 부합한다. "
        "다만 delivery 1-day에서는 동일한 패턴이 확인되지 않았기 때문에, horizon 효과와 target 유형 효과를 분리하여 해석해야 한다."
    ))

    parts.append(heading("5.4 Non-TabNet Importance Evidence", 2))
    parts.append(paragraph(
        "성능 차이만으로는 모델이 실제로 어떤 변수군에 의존했는지 알기 어렵다. "
        "이에 본 연구는 1-day horizon에 대해 group permutation importance를 계산하여 history, calendar, categorical ID, raw weather, binary weather의 상대적 기여를 비교하였다. "
        "Table 2는 pickup과 delivery의 1-day 결과를 모델별로 정리한 것이다."
    ))
    parts.append(table([
        ["Dataset/Model", "Strongest groups", "Weather groups"],
        ["Pickup 1-day / XGBoost", "history 197.95, categorical ID 2.50, calendar 1.51", "binary weather 0.204, raw numeric weather -0.168"],
        ["Pickup 1-day / HGB", "history 198.23, calendar 1.14, categorical ID 0.71", "binary weather -0.025, raw numeric weather -0.378"],
        ["Delivery 1-day / XGBoost", "history 92.65, categorical ID 0.39, calendar 0.22", "binary weather -0.273, raw numeric weather -0.694"],
        ["Delivery 1-day / HGB", "history 97.31, categorical ID 0.34", "binary weather -0.110, raw numeric weather -0.496"],
    ]))
    parts.append(paragraph(
        "두 dataset 모두에서 가장 큰 기여를 보인 변수군은 history였다. Pickup 1-day에서는 history group의 importance가 약 198 수준으로 나타났고, delivery 1-day에서도 90 이상으로 다른 변수군을 크게 상회했다. "
        "이는 도시 물류 수요예측에서 과거 수요 패턴이 여전히 가장 강한 예측 신호임을 의미한다. "
        "Weather group의 importance는 이에 비해 매우 작았다. Pickup XGBoost에서는 binary weather가 0.204의 양의 group importance를 보여 binary representation의 보조적 역할을 지지했지만, HGB에서는 그 값이 음수였고 delivery에서도 weather group은 일관된 양의 기여를 보이지 않았다. "
        "따라서 본 연구의 주장은 날씨가 수요를 지배한다는 것이 아니라, 특정 조건에서 weather representation이 history와 region effect 위에 작은 보정 신호를 제공할 수 있다는 데 있다."
    ))
    parts.append(image_block("rId3", FIGURES[2]["caption"], FIGURES[2]["cx"], FIGURES[2]["cy"]))

    parts.append(heading("5.5 TabNet Stability and Feature Selection", 2))
    parts.append(paragraph(
        "TabNet 실험은 pickup 1-day 조건에서 binary weather hypothesis를 다른 모델 구조로 보조 검토하기 위해 수행하였다. "
        "15개 seed와 4개 representation 조건을 비교한 결과, 평균 성능 기준으로는 binary representation이 가장 낮은 MAE와 WAPE를 보였다. "
        "그러나 seed-level comparison은 보다 조심스러운 해석을 요구한다."
    ))
    parts.append(table([
        ["Representation", "MAE mean", "MAE std", "WAPE mean", "R² mean"],
        ["binary", "29.769572", "2.429180", "10.742977", "0.948864"],
        ["none", "30.261604", "2.679014", "10.920536", "0.945731"],
        ["raw_numeric", "30.621592", "2.598823", "11.050446", "0.945506"],
        ["raw_plus_binary", "30.175383", "2.385433", "10.889422", "0.946799"],
    ]))
    parts.append(table([
        ["Comparison", "Mean delta MAE", "Median delta MAE", "Negative rate"],
        ["binary - raw", "-0.852019", "-0.592347", "60.0%"],
        ["binary - none", "-0.492031", "0.184379", "46.7%"],
        ["raw_plus_binary - binary", "0.405811", "-0.326432", "53.3%"],
    ]))
    parts.append(table([
        ["Best representation", "Seed count"],
        ["none", "5"],
        ["raw_plus_binary", "5"],
        ["binary", "3"],
        ["raw_numeric", "2"],
    ]))
    parts.append(table([
        ["Group", "Importance mean"],
        ["categorical ID", "0.492427"],
        ["history", "0.437941"],
        ["calendar", "0.040023"],
        ["binary weather", "0.018683"],
        ["raw numeric weather", "0.010926"],
    ]))
    parts.append(paragraph(
        "평균 MAE는 binary가 29.77로 가장 낮았고 raw_numeric은 30.62로 가장 높았다. Binary-minus-raw MAE의 평균 delta도 -0.852로 binary representation에 유리했다. "
        "그러나 binary가 raw를 이긴 비율은 60%였고, seed별 최적 representation에서는 none과 raw_plus_binary가 각각 5회로 binary보다 자주 선택되었다. "
        "즉 TabNet 평균 성능은 binary weather를 지지하지만, seed-level stability는 충분히 강하지 않다. "
        "Feature selection에서도 같은 결론이 나타난다. Binary weather group의 평균 importance는 raw numeric weather보다 높았지만, 전체 importance의 대부분은 categorical ID와 history에 집중되었다. "
        "따라서 TabNet 결과는 primary evidence가 아니라, tree-based 결과와 importance evidence를 보완하는 auxiliary evidence로 해석하는 것이 적절하다."
    ))
    parts.append(image_block("rId4", FIGURES[3]["caption"], FIGURES[3]["cx"], FIGURES[3]["cy"]))

    parts.append(heading("5.6 Threshold Sensitivity Results: 전체 조합 실험 후 작성 예정", 2))
    parts.append(paragraph(
        "본 절은 피드백을 반영한 전체 threshold 조합 실험 완료 후 작성한다. "
        "향후 heavy_rain_mm, hot_c, humid_pct, windy_kmh, cloudy_pct의 가능한 조합 전체를 실험하고, dataset별 및 model별 binary-over-raw rate, mean delta MAE, worst/best delta MAE를 제시한다. "
        "본문에는 요약표와 핵심 해석을 두고, 전체 threshold grid 결과는 Appendix G에 배치한다."
    ))

    parts.append(heading("6. Discussion", 1))
    parts.append(heading("6.1 Weather Representation as a Data-Centric Design Choice", 2))
    parts.append(paragraph(
        "본 연구의 결과는 모델 구조보다 feature representation의 선택이 예측 성능에 영향을 줄 수 있음을 보여준다. "
        "Raw numeric weather는 관측된 수치를 보존한다는 점에서 정보 손실이 적지만, 모델이 수치와 수요 사이의 비선형 관계를 충분히 학습해야 한다. "
        "Binary operational encoding은 반대로 정보의 해상도를 낮추지만, 운영적으로 해석 가능한 상태를 명시한다. "
        "Pickup daily에서 binary representation이 상대적으로 좋은 성능을 보인 것은, 해당 task에서 날씨의 세부 수치보다 하루의 상태 요약이 수요 변동을 설명하는 데 더 적합했을 가능성을 시사한다."
    ))
    parts.append(heading("6.2 Why Is Pickup Daily the Strongest Setting?", 2))
    parts.append(paragraph(
        "Pickup daily에서 효과가 가장 강하게 나타난 이유는 두 가지 관점에서 해석할 수 있다. "
        "첫째, daily aggregation에서는 단기적인 수요 변동보다 하루 단위의 전반적 조건이 더 중요할 수 있다. 이 경우 강수, 고온, 습도, 흐림과 같은 상태 정보가 raw numeric weather보다 행동 조건을 더 압축적으로 표현할 수 있다. "
        "둘째, pickup demand는 소비자가 직접 이동하거나 매장 방문을 결정하는 과정과 관련될 가능성이 있다. "
        "날씨가 외출 부담을 변화시킨다면 pickup daily demand는 delivery demand보다 날씨 상태에 더 민감하게 반응할 수 있다. "
        "다만 본 연구의 결과는 예측 성능에 기반한 해석이며, 날씨가 실제 행동 변화를 유발했다는 인과적 증거로 해석해서는 안 된다."
    ))
    parts.append(heading("6.3 Why Does Delivery Demand Not Fully Generalize?", 2))
    parts.append(paragraph(
        "Delivery demand는 소비자 수요뿐 아니라 dispatch capacity, rider availability, platform constraints, delivery delay의 영향을 받을 수 있다. "
        "따라서 날씨의 영향은 pickup보다 복합적으로 나타날 수 있으며, pickup에서 발견된 binary weather insight가 delivery로 그대로 일반화되지 않은 것으로 해석할 수 있다."
    ))
    parts.append(heading("6.4 Weather as Incremental Predictive Signal", 2))
    parts.append(paragraph(
        "본 연구의 결과를 과도하게 해석하지 않기 위해서는 weather feature의 상대적 위치를 명확히 해야 한다. "
        "Group importance와 TabNet feature selection은 모두 history와 categorical ID가 가장 중요한 변수군임을 보여준다. "
        "이는 도시 물류 수요가 강한 반복성과 공간적 이질성을 갖는다는 기존 직관과도 일치한다. "
        "Weather feature는 이러한 핵심 구조를 대체하지 않는다. 대신 특정 target과 horizon에서 이미 강한 history/region 기반 예측 위에 남아 있는 오차를 일부 줄이는 보조 정보로 작동한다. "
        "따라서 본 연구의 실무적 함의는 날씨 변수를 크게 강조하는 것이 아니라, weather feature를 사용할 때 raw numeric form만을 기본값으로 두지 말고 운영 상태 기반 representation을 함께 검토할 필요가 있다는 점이다."
    ))
    parts.append(heading("6.5 Interpretation of TabNet Evidence", 2))
    parts.append(paragraph(
        "TabNet 평균 성능과 feature selection은 binary weather를 보조적으로 지지한다. "
        "그러나 binary가 raw를 이긴 seed 비율이 60%이고, best representation by seed에서는 none과 raw_plus_binary도 자주 선택되었다. "
        "따라서 TabNet은 primary evidence가 아니라 tree-based performance matrix와 group importance evidence를 보완하는 auxiliary evidence로 해석한다."
    ))
    parts.append(heading("6.6 Planned Role of Full Threshold Sensitivity", 2))
    parts.append(paragraph(
        "Binary threshold가 임의적이라는 비판을 줄이기 위해 전체 조합 threshold sensitivity가 필요하다. "
        "이 분석은 baseline threshold 주변의 모든 조합에서 pickup 1-day의 binary-over-raw 결론이 유지되는지, delivery 1-day에서는 모델 의존성이 지속되는지 확인한다. "
        "추가 실험 완료 전까지 threshold robustness에 대한 강한 결론은 유보한다."
    ))
    parts.append(heading("6.7 Limitations", 2))
    parts.append(paragraph(
        "본 연구에는 몇 가지 한계가 있다. 첫째, 분석은 예측 성능 비교에 기반하므로 날씨와 수요 변화 사이의 인과 효과를 식별하지 않는다. "
        "둘째, 결과는 LaDe dataset의 지역, 기간, 수집 방식에 의존하며, 다른 도시나 장기 기간으로 일반화되기 위해서는 추가 검증이 필요하다. "
        "셋째, 날씨 데이터의 집계 방식과 API 품질은 feature construction에 직접 영향을 줄 수 있다. "
        "넷째, delivery와 short horizon에서는 effect size가 작거나 모델 의존적으로 나타났기 때문에, binary weather encoding을 모든 도시 물류 예측 문제에 적용 가능한 일반 방법으로 제시할 수는 없다. "
        "마지막으로 TabNet 결과는 평균 성능에서는 우호적이었지만 seed-level stability가 제한적이었으므로 보조 근거로만 사용한다. "
        "Threshold sensitivity 결과는 전체 조합 실험 완료 후 최종 robustness evidence로 추가될 예정이다."
    ))

    parts.append(heading("7. Conclusion", 1))
    parts.append(paragraph(
        "본 연구는 도시 물류 수요예측에서 날씨 feature를 어떤 representation으로 구성하는지가 예측 성능에 미치는 영향을 분석하였다. "
        "LaDe pickup 및 delivery demand를 대상으로 한 비교 결과, binary operational weather encoding은 pickup 1-day forecasting에서 가장 뚜렷한 성능 개선을 보였다. "
        "그러나 이 효과는 delivery demand와 short-horizon forecasting으로 일관되게 확장되지 않았다. "
        "따라서 binary weather encoding은 보편적으로 우월한 표현 방식이라기보다, 특정 수요 유형과 aggregation 수준에서 유효한 data-centric feature design으로 이해하는 것이 적절하다. "
        "Importance analysis와 TabNet feature selection은 날씨 feature가 demand history와 spatial categorical feature를 대체하지 않으며, 제한된 조건에서 예측 오차를 보정하는 incremental signal에 가깝다는 점을 보여준다. "
        "향후 전체 threshold 조합 sensitivity analysis를 통해 이러한 결론이 threshold 선택에 얼마나 안정적인지 추가 검증할 것이다."
    ))
    parts.append(heading("7.1 Research Questions에 대한 종합 해석", 2))
    parts.append(table([
        ["RQ", "종합 해석"],
        ["RQ1", "Pickup 1-day에서는 binary가 raw보다 유리하지만, 전체 조건에서 보편적 우월성은 확인되지 않았다."],
        ["RQ2", "Pickup insight는 delivery로 완전히 일반화되지 않는다."],
        ["RQ3", "Short horizon에서는 binary effect가 약하거나 유지되지 않는다."],
        ["RQ4", "Weather는 history/region보다 훨씬 작은 보조 신호이다."],
        ["RQ5", "TabNet은 보조적으로 지지하지만 강한 안정성 증거는 아니다."],
        ["RQ6", "전체 조합 threshold sensitivity 실험 완료 후 답변한다."],
    ]))

    parts.append(heading("8. Appendix", 1))
    for appendix in [
        "Appendix A. Dataset Schema: 원본 LaDe field, target construction, city/region/AOI identifier, weather schema.",
        "Appendix B. Feature List: history, calendar, categorical ID, raw numeric weather, binary weather feature 전체 목록.",
        "Appendix C. Model Hyperparameters: XGBoost, HGB, TabNet 설정과 Random Forest 제외 이유.",
        "Appendix D. Full Dataset-Horizon Results: model별, dataset별, horizon별 전체 metrics.",
        "Appendix E. Full TabNet Seed-Level Results: 15 seeds x 4 representations 결과.",
        "Appendix F. Importance Analysis Details: permutation 반복 횟수, scoring metric, group definition.",
        "Appendix G. Full Threshold Sensitivity Results: 피드백 반영 후 전체 threshold 조합 결과.",
        "Appendix H. Reproducibility Commands: 실행 명령어, output directory, random seed, package version, Python version, compute environment.",
    ]:
        parts.append(bullet(appendix))

    parts.append(heading("9. References", 1))
    parts.append(paragraph(
        "References에는 LaDe dataset, urban logistics demand forecasting, weather-aware forecasting, external covariates and feature engineering, data-centric AI, XGBoost/HGB/TabNet, permutation importance 관련 문헌을 포함한다. "
        "본문의 실험 범위와 직접 연결되지 않는 해석 기법은 배경 수준에서만 제한적으로 언급하며, 실제로 수행하지 않은 분석을 결과 해석의 근거로 사용하지 않는다."
    ))

    return "".join(parts)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    body = paper_body()
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml())
        zf.writestr("_rels/.rels", rels_xml())
        zf.writestr("word/document.xml", document_xml(body))
        zf.writestr("word/styles.xml", styles_xml())
        zf.writestr("word/_rels/document.xml.rels", document_rels_xml())
        for i, fig in enumerate(FIGURES, start=1):
            src = ROOT / fig["path"]
            if not src.exists():
                raise FileNotFoundError(src)
            zf.write(src, f"word/media/image{i}.png")
    print(OUT)


if __name__ == "__main__":
    main()
