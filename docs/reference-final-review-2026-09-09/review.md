# Reference 수정본 전체 검토

검토일: 2026-09-09

대상: `docs/전준혁_LADE_수정중(Reference).docx` — 사용자가 지칭한 이름과 달리 실제 파일명에는 ‘수정중’이 들어 있다. 해당 Reference 파일의 초록부터 References까지 모든 본문 문단·표를 읽고, 삽입된 그림 5개의 PNG 표현도 확인하였다. Word 문서를 PDF로 렌더링한 페이지 배치 검사는 하지 않았다. 원본 DOCX와 실험 코드는 수정하지 않았다.

본문 위치는 [추출본](manuscript-extracted.txt)의 B 번호로 표시한다. B 번호는 Word XML 본문 요소 번호이며 페이지 번호가 아니다. [인용 위치 목록](citation-locations.json), [수치 재계산 결과](numeric-checks.json)를 함께 저장하였다.

참고문헌 32편의 번호와 본문 사용 위치를 모두 대조했다. 출판사·저자 공개 자료를 이번에 다시 확인한 결과와 [이전 32편 검토](../reference-audit-2026-09-09/review.md)를 함께 사용했다. 이번에 모든 참고문헌 전문을 처음부터 끝까지 다시 읽었다는 의미는 아니다. 접근 가능한 관련 본문, 초록, 서지정보를 구별했으며 미확인 항목은 아래에 표시했다.

## 판정

현재 파일은 최종 제출본으로 확정하기 어렵다. Related Work의 연구 연결은 개선되었고 핵심 성능 수치 상당수는 저장 결과와 일치한다. 그러나 참고문헌 서지 오류가 남았으며, **일 단위 날씨 표현의 실제 정의, 기상 정보의 이용 시점, 임계값 실험의 누락·조건 불일치, 중요도 계산 및 보고 방식**은 연구 해석에 직접 영향을 주므로 우선 수정해야 한다.

## 1. 우선 해결해야 하는 실험·해석 문제

### 1.1 일 단위 입력은 0/1이 아니라 시간별 상태의 비율이다

위치: 초록 B3, Introduction B7, Related Work B18, §3.2 B34–39, §5.2 B94, Conclusion B99. Fig. 2에는 시간별 지표 생성 후 평균 집계 과정이 보이지만 본문에는 그 의미가 명시되지 않았다.

코드 `scripts/build_weather_features.py:12`는 시간별 기상값에서 여섯 0/1 지표를 생성한다. 이어 `scripts/train_xgboost_weather_ablation.py:144`의 `aggregate_weather_to_freq`는 강수량을 합산하고 다른 수치형 변수와 이진 지표를 평균한다. 따라서 1일 단위의 is_hot은 고온 여부가 아니라 고온 시간 비율이다. 실제 `archive/city_weather_hourly_features.csv`의 Chongqing 2020-05-03은 시간별 자료 24개에서 is_hot 평균이 0.25이다.

권장 설명:

> 시간별 기상 자료에 임계값을 적용하여 0/1 상태 지표를 생성하였다. 30분 및 1시간 과제에서는 해당 시간의 지표를 사용하고, 일 단위 과제에서는 시간별 지표의 평균을 사용하여 각 상태가 나타난 시간의 비율을 나타냈다. 이하 binary 표현은 이와 같이 시간별 이진 상태에서 파생한 특성을 의미한다.

이 구별은 명칭만의 문제가 아니다. 하루 평균 기온과 고온 시간 비율은 서로 다른 시간적 요약이다. 고온 시간 비율은 하루 평균 기온만으로 복원할 수 없다. 따라서 일 단위 결과는 ‘동일한 일별 입력값을 단순히 0/1로 바꾼 효과’가 아니라 **시간별 원자료를 서로 다르게 요약한 효과**도 포함한다. RQ·초록·Discussion에서 이 범위를 밝혀야 한다. 현재 결과를 유지하려면 설명을 실제 구현에 맞추면 된다. 하루 단위의 순수한 0/1 비교를 주장하려면 별도 실험이 필요하다.

Table 2의 5 mm도 **시간별 강수량 기준**이다. 일 강수량 5 mm 기준으로 읽히지 않도록 단위를 구체화해야 한다.

### 1.2 사후 기상 자료를 이용한 비교와 실제 사전 예측을 구분해야 한다

위치: §3.1 B23–25, 전반의 forecast horizon 표현, 실용적 함의 B94, 한계 B97.

`scripts/fetch_openmeteo_weather.py:72`는 Open-Meteo Historical Weather API를 사용한다. `prepare_data`는 목표 수요와 같은 시간 bucket의 날씨를 결합한다. 일 단위에서는 목표일 전체의 기상값을 집계한다. 따라서 현재 코드만으로는 예측 발행 시점에 실제 이용 가능한 예보값을 사용했다고 볼 수 없다. Historical API의 자료를 모두 직접 관측값이라고 단정하는 것도 피해야 한다.

시간순 train/validation/test 분할은 필요하지만, 목표 구간의 기상 정보가 사전에 이용 가능했는지까지 보장하지는 않는다. 원고에는 기상 자료 출처, 이용 API/자료 종류, 도시 대표 좌표, 시간대, 공간·시간 결합, 수집 기간을 기재하고, 실험이 **대상 구간의 과거 기상 자료를 알고 있는 조건에서 표현을 비교한 분석**임을 밝혀야 한다. 실제 예보 기반 예측 성능은 후속 검증 범위로 구분한다.

또한 현재 30분·1시간·1일은 우선 수요의 집계 간격이다. ‘예측을 언제 발행하고 어느 미래 구간을 예측하는가’를 추가 정의하기 전에는 이를 각각 정확히 그만큼 앞선 forecast horizon으로 단정하지 않는 편이 정확하다. 수요 lag와 rolling은 `shift`로 과거값을 사용하고 있으나 기상 정보의 이용 시점은 별도 문제다.

### 1.3 Pickup full-factorial 결과가 원고의 실행 수·동일 조건 설명과 다르다

위치: §4.1 B58–62, Discussion B91, Fig. 1의 243 combinations 설명.

`archive/weather_threshold_sensitivity_full_factorial/pickup_1440m/threshold_sensitivity_overview.csv`는 485행이다. HGB는 243개, XGBoost는 **242개** 조합이다. XGBoost에서 `h28_u75_r3_w15_c70` 조합이 없다. 해당 조합의 `result/metrics_summary.csv`에도 HGB만 있으며 `RUN_CONFIG.json`은 models=hist_gradient_boosting, seeds=42이다. 나머지 242개 조합은 두 모델·seeds=42,7,2024이다.

따라서 현재 자료로 ‘XGBoost 243개 조합 모두’ 또는 모든 조합을 동일한 seed 조건으로 평가했다고 쓸 수 없다. 저장된 XGBoost 242개 결과는 모두 음수이고 평균 -1.445717, 중앙값 -1.442951로 원고의 반올림 값과 일치한다. HGB의 96.7%, 평균 -0.459825도 저장 결과와 일치하지만 첫 조합만 단일 seed 결과가 섞였다.

Delivery는 두 모델 모두 243개 조합, 세 seed로 구성되어 있고 원고 통계와 일치한다.

조치: 누락된 pickup 첫 조합을 나머지와 같은 조건으로 보완한 뒤 요약을 다시 계산하거나, 현재 보고 가능한 조합 수와 불균일한 seed 조건을 정확하게 표시한다. 이번 요청은 검토이므로 재학습은 실행하지 않았다.

### 1.4 기본 성능 실험과 임계값 실험에서 XGBoost raw 기준값이 다르다

같은 raw 날씨 표현의 평균 MAE가 다음처럼 다르다.

| 과제 | 기본 matrix raw MAE | full-factorial raw MAE |
|---|---:|---:|
| Pickup 1-day / XGBoost | 29.557826 | 29.477484 |
| Delivery 1-day / XGBoost | 36.746031 | 37.468744 |

임계값만 바꾸면 원시 날씨 입력 자체는 바뀌지 않는다. 실험 환경, 패키지 버전, 실행 코드, 입력 파일, 학습 설정 중 어떤 차이 때문인지 확인해야 한다. 원인을 이번 자료만으로 단정하지 않았다. 각 실험 내부의 비교가 곧 무효라는 뜻은 아니지만, 서로 완전히 같은 실험 조건이라는 설명에는 근거가 더 필요하다. HGB의 기본 기준값은 일반 full-factorial 조합과 일치하며 pickup 첫 단일-seed 조합만 다르다.

### 1.5 Group permutation의 평가 집합과 구현 설명이 코드와 다르다

위치: §4.3 B70–72, §5.1 B92, Fig. 1.

원고는 validation MAE라고 쓰지만 현재 `scripts/train_weather_binary_hypothesis.py:819`는 group_permutation_rows에 `X_eval`, `test_df['order_count']`, test 예측값을 전달한다. 따라서 **현재 구현은 test 기준**이다. 과거 실행에 다른 코드가 사용되었다면 해당 버전을 확인해야 하며, 현재 확인된 코드 기준으로 validation이라는 설명은 맞지 않는다.

또한 같은 파일 `:328`의 함수는 그룹에 속한 각 열을 **서로 다른 순열로 독립적으로** 섞는다. 그룹 내부 구조를 보존하는 하나의 공동 행 순열이 아니다. 이 방식은 수요 lag 간 관계와 one-hot의 유효 조합까지 깨뜨릴 수 있어 ‘그룹을 제거했을 때의 독립적 기여’처럼 해석하면 안 된다. 시간·도시 의존성을 보존하는 조건부 중요도도 아니다.

현재 구현을 유지하면 섞는 방식, 반복 수(설정상 5회), seed 평균, 평가 집합을 명시해야 한다. 그룹 내부 관계를 보존하는 공동 순열을 의도했다면 코드를 바꾸고 중요도를 재계산해야 한다. 현재 197.95 대 0.204의 규모 차이를 정보의 절대 기여 비율로 해석해서는 안 된다.

### 1.6 중요도 표 한 칸의 수치가 원자료와 다르다

위치: §4.3의 두 번째 Table 5, B73.

Delivery 1-day / HGB / Calendar가 원고에는 **0.00**이다. `archive/weather_binary_importance_delivery_1d_nontabnet/group_permutation_importance.csv`의 seed 평균은 **-0.366756**, 소수 둘째 자리로 **-0.37**이다. 나머지 표 값은 저장된 seed 평균과 반올림 범위에서 일치한다. 음수 중요도를 0으로 절단했다는 설명도 없으며 다른 음수 셀은 유지되어 있으므로 이 셀을 수정해야 한다.

### 1.7 예측 기여의 과도한 해석을 줄여야 한다

위치: B72 ‘history feature만으로는 설명되지 않는 정보’, B86 ‘추가적인 예측 정보’, B99 ‘유용한 추가 신호’.

원시 날씨와 그 파생 특성이 함께 입력된 모델에서 개별 그룹의 순열 중요도는 독립적인 추가 정보의 존재를 증명하지 않는다. TabNet의 attention 기반 중요도 역시 해당 그룹을 추가했을 때의 성능 향상을 직접 측정하지 않는다.

권장 대체:

> Pickup 1-day XGBoost에서는 이진 날씨 그룹을 교란했을 때 평가 MAE가 평균 0.204 증가하였다. 이는 해당 모델이 이진 날씨 특성을 예측에 활용했음을 보여주는 보조 근거이며, 다른 입력과 구분되는 독립적인 정보 기여를 뜻하지는 않는다.

평가 집합은 1.5 확인 결과에 맞춰 test 또는 validation을 정확히 기재한다.

## 2. 처음부터 끝까지의 절별 검토

### 초록

- B3의 raw 대비 평균 MAE 0.82 개선은 기본 matrix의 **두 모델 평균** 0.817113과 일치한다. HGB 개선 0.196568, XGBoost 개선 1.437658의 평균임을 밝히면 정확하다.
- none 대비 평균 개선은 0.089083이고 HGB에서는 binary가 none보다 나쁘다. ‘raw보다 우수’와 ‘날씨 미사용보다 우수’를 분리해야 한다.
- binary의 실제 일 단위 정의, forecast horizon의 의미를 1.1–1.2에 맞춰 수정한다.
- ‘해석 가능성에 차이’는 해석 가능성을 평가하는 별도 척도가 없으므로 ‘특성 활용 양상에 차이’가 더 정확하다.

### 1. Introduction

- B6 `[4–6,16,21]`은 다섯 기상 변수를 직접 사용한 사례의 근거로 부적절하다. [6]은 data-centric AI survey이고 [21]은 전력 수요 연구다. [16]은 아직 정확한 출판정보·관련 본문을 확보하지 못했다. [4]·[5]의 확인 범위만으로 다섯 변수 전체의 사용을 묶어 단정할 수도 없다.
- `[16,17]`로 시간대·요일·휴일·지역·수요 반복성·날씨 전체를 한 번에 뒷받침하는 문장도 범위가 너무 넓다. 확인된 시공간 수요 논의 [2,3]와 날씨 가치 [4,5,7]를 문장별로 분리하는 편이 낫다.
- B7의 이진화에 따른 단순화·정보 손실 설명은 RQ1 동기로 좋다. 그러나 ‘왜 집하/배송·시간 단위를 나누는지’, ‘왜 중요도를 함께 보는지’가 아직 짧다. 이 두 동기를 1–2문장 보완하면 RQ2·RQ3까지 자연스럽다.
- B11 RQ3는 모든 target/horizon에서 모델 간 일관성을 비교한 것처럼 읽힌다. TabNet은 pickup 1-day만 수행했으므로 그 범위를 명시하고 ‘독립적 예측 기여’ 대신 ‘상대적 중요도/활용 양상’을 사용한다.
- 음식 배달은 관련 분야의 배경이고 LaDe는 택배 집하·배송 이벤트다. 이벤트 완료 건수와 고객 주문 발생량을 같은 의미로 사용하지 않도록 구분한다.

### 2. Related Work

- Hess의 날씨 특성 실험과 비개선 결과, Rabanser의 대상 시계열 이산화와 날씨 이진화의 구분이 반영되어 논지가 개선됐다.
- [20] Grinsztajn, [32] Rabanser로 교체된 것은 확인했다. 이 두 문헌을 이전 [20] 의료·[32] 구조공학 문헌과 혼동하지 않았다.
- `[6,22,23]`은 일반적 data-centric 관점에는 사용할 수 있으나 [23]은 workshop 소개 성격이며 새로운 실험 근거가 아니다. [6] 중심으로 압축할 수 있다.
- B18 ‘Gradient boosting 과 XGBoost모델’은 상위 계열과 그 구현을 병렬로 쓴 표현이다. **‘XGBoost와 HistGradientBoostingRegressor(HGB)’**로 고친다.
- 단락 구조는 유지해도 좋다. 필요한 수정은 실험의 실제 날씨 표현 정의와 모델 이름 정리다.

### 3. Experimental Design

- §3.1의 최종 모델링 행 수 6개와 시작·종료 시점은 각 `DATASET_CHECK.json`과 일치한다. 원본 1천만여 이벤트를 이번에 다시 전수 집계하지는 않았다.
- B23에서는 AOI를 집계 key에서 제외하지만 B34에서는 aoi_id가 AOI 차이를 나타낸다고 설명한다. 현재 코드에서는 AOI 없는 자료에 **상수 `aoi_id='all'`**을 넣는다. 실질 공간 정보는 city와 region_id라고 설명해야 한다. Table 1의 AOI 수는 원자료의 범위라고 명확히 표시한다.
- 구체적인 train/validation/test 날짜와 각 행 수, 도시 이름, calendar 특성 목록, 범주형 인코딩 방법, 모델 주요 설정과 패키지 버전이 필요하다. Fig. 1의 primary 3 seeds·144 fits는 `2 targets × 3 intervals × 2 models × 4 representations × 3 seeds`와 맞지만 본문에는 seed 목록이 없다. 기본 설정은 42,7,2024이다.
- 과거 수요의 rolling은 `shift(1)` 이후 계산한다는 점을 명시하면 시간적 누수 방지 설명이 구체적이다. 검증·테스트 구간에서 이전 실제 수요를 순차적으로 이용하는 평가인지도 설명해야 한다.
- Table 2는 여섯 특성을 설명하면서 실제 표에는 rainy, heavy rain, hot, humid 네 행만 있다. **windy, cloudy 두 행을 추가**한다.
- B39의 full-factorial 실험 수행 문장에 붙은 `[24,32]`는 그 설계의 직접 근거가 아니다. 본 연구가 정한 실험 설계는 그대로 설명하고 해당 인용은 제거하는 편이 적절하다.
- B41의 TabNet 자체 방법 출처는 [11]이다. [14]는 모델 비교, [29]는 수치형 임베딩 연구이므로 본 연구의 15-seed TabNet 실행을 뒷받침하는 인용으로 묶지 않는다.
- MASE 출처가 [13]으로 수정된 점은 맞다. 다만 코드의 `mase`는 여러 지역을 연결한 `train_actual.diff()`를 분모로 사용한다. 지역별 naive 오차를 계산한 통상적 panel MASE와 다르고 지역 경계의 차이도 섞인다. MASE를 보고하려면 정의·구현을 바로잡아야 한다. 본문 핵심인 MAE/WAPE 오류라는 뜻은 아니다.
- Fig. 3은 결과 그림인데 Experimental Design 끝에 배치되어 있다. Results의 기본 성능 비교로 옮기는 편이 논리적이다.

### 4. Results

- 현재 순서는 임계값 민감도가 기본 성능 비교보다 먼저 나온다. **기본 표현 비교 → target/interval별 차이 → 임계값 민감도 → 중요도·TabNet** 순서가 RQ와 잘 맞는다.
- Table 3이 없고 Table 5가 두 개다. 기본 성능의 절대값 표를 Table 3으로 추가한 뒤 후속 표를 순차 번호로 정리하거나 전체 표를 다시 번호화한다. 현재 Fig. 3과 Fig. 4는 WAPE 부분에서 같은 결과를 중복 제시한다. 절대값 표와 핵심 비교 그림으로 역할을 나누면 좋다.
- Fig. 3·4의 방향은 기본 matrix와 부합한다. Pickup 일 단위 binary의 none 대비 WAPE는 HGB **+0.068 p.p.**, XGBoost **-0.133 p.p.**이다. 두 모델 모두 raw보다 좋지만 두 모델 모두 none보다 좋은 것은 아니다. §4.2에서 이 수치를 직접 설명하면 ‘조건부 효과’가 구체적이 된다.
- 일 단위 및 단기 과제를 MAE/WAPE로 함께 제시하는 것은 괜찮지만 독립적인 두 확인 근거로 설명하지는 않는다. 동일 평가 표본의 pooled WAPE는 `100 × MAE / mean(abs(y))`이므로 MAE와 순위가 같다. 절대 오차와 수요량 대비 오차를 각각 설명하는 목적이다.
- B47 ‘none baseline보다 일관되게 낮은 성능’은 의미가 모호하다. ‘none baseline보다 예측 오차가 큰 경우’로 고치면 방향이 명확하다.
- 임계값 수치의 대부분은 재계산과 일치하지만 1.3의 조합 누락과 seed 불일치를 먼저 해결해야 한다. 조합별 승률은 선택한 grid 내 비율이며 통계적 유의확률이나 다른 기간 재현 확률이 아니다.
- Table 6·7 수치는 저장된 TabNet 요약·15-seed 비교와 일치한다. ‘Stability and Feature Importance’를 유지한다면 두 성능 표는 목적에 맞는다. 표를 삭제해야 하는 것은 아니다.
- B82는 모든 행을 binary−비교대상으로 설명하지만 Table 7 세 번째 행은 **raw_plus_binary−binary**다. 설명을 ‘각 비교의 앞 표현 MAE에서 뒤 표현 MAE를 뺀 값; Negative rate는 앞 표현 MAE가 더 낮은 seed 비율’로 바꾸거나 모든 행의 뺄셈 방향을 통일한다. 방향을 바꾸면 평균·중앙값·승률도 함께 바꿔야 한다.
- Fig. 5의 평균은 저장 그룹 요약과 맞는다. error bar는 저장된 seed 표준편차와 대응하므로 캡션에 **15 seeds, mean ± SD**를 밝힌다. 일부 평균−SD가 음수여서 그림 하단에 잘려 보이지만 실제 음수 importance를 뜻하는 것은 아니다. 평균 중요도와 성능의 seed 안정성을 구분한다.

### 5. Discussion

- §5.1은 결과를 과제별로 정리하고 있어 RQ1·RQ2에 대응한다. 다만 임계값 실행 수, 중요도 평가 집합, binary 정의를 수정해야 한다.
- ‘일 단위의 weather state와 target이 잘 맞았기 때문’은 가설로 표시되어 있어 단정은 피했으나, 실제로는 시간별 상태 비율이라는 집계 차이가 핵심이다. 시간적 단위의 효과를 직접 분리 검증한 것은 아니라고 명시한다.
- B94 ‘raw numeric weather보다 낮은 성능이 실제 운영상 추가적인 가치’는 문맥상 **‘raw numeric weather보다 낮은 예측 오차’**의 오기다.
- Discussion에 선행연구 인용이 전혀 없다. 과도하게 늘릴 필요는 없으나 Hess [2]의 날씨 비개선 결과와 조건부 효과, Rabanser [32]·Gorishniy [29]와 표현 변환의 범위 차이, [31]과 중요도 해석의 한계를 필요한 곳에 연결하면 결과 반복을 줄일 수 있다.
- §5.3의 restaurant availability는 택배 데이터인 LaDe의 직접적인 운영 변수와 맞지 않는다. 음식 배달로 확장하는 후속 연구라고 한정하거나 집하 요청·처리 용량·기사 공급 등 실제 도메인 변수로 정리한다.
- 한계에는 사후 기상 자료 사용, 한 번의 시간순 분할, 시간별 이진 지표의 일별 집계, 중요도 교란 방식이 포함되어야 한다. RF 제외보다 이 항목들이 연구 해석에 더 중요하다.

### 6. Conclusion

- B99 첫 구절 **‘본 연구는 본 연구는’** 중복을 삭제한다.
- 모든 과제로 일반화하지 않는 결론은 적절하다.
- raw 대비 개선과 none 대비 개선을 구분하고, 날씨 정보를 새로 만들어 낸다는 인상을 주는 표현을 피한다. 실제 배차·비용·서비스 수준을 평가하지 않았으므로 ‘실용성 입증’보다는 ‘후속 운영 검증의 필요성’에 맞춘다.

## 3. 참고문헌 32개와 인용 위치 점검

본문에는 [1]–[32]가 모두 한 번 이상 등장한다. 번호가 빠진 문제는 없다. 그러나 등장 여부와 인용 적합성은 별개이며, 서지 오류가 여럿 남아 있다. 아래 ‘유지’는 현재 인용 맥락의 적합성 판단이지 모든 문헌의 전면적 전문 검증 완료 표시가 아니다.

| 번호 | 판정 및 수정 사항 | 근거/확인 범위 |
|---|---|---|
| 1 | LaDe 데이터 출처로 유지. 출판본 페이지 5991–6002를 보완할 수 있다. 완료 이벤트를 주문 발생과 구분한다. | [LaDe 원문](https://arxiv.org/pdf/2306.10675), 이전 본문 확인 |
| 2 | 도시 수요 패턴·날씨 외부정보 비개선 결과의 인용 적합. | [저자 공개 출판본 Appendix B](https://code.webartifex.biz/alexander/urban-meal-delivery-demand-forecasting/raw/branch/main/paper_published_in_tre.pdf), 이전 관련 본문 확인 |
| 3 | **저자 오류. Yu, X., Lan, A., & Mao, H.**로 수정. Peng·Zhu·Liu가 아니다. | [출판사 인용정보](https://www.mdpi.com/2079-8954/11/10/485/notes), 이번 재확인 |
| 4 | 전자상거래 판매·자원 계획의 날씨 가치로 유지. 다섯 기상 변수를 모두 사용했다는 근거로는 부족. | [출판사 초록](https://journals.sagepub.com/doi/abs/10.1111/poms.12721), 전문 미확인 |
| 5 | 소매 판매의 날씨 반영 예측으로 유지. 서지 기본정보 일치. | [대학 저장소](https://biblio.ugent.be/publication/8604299), 초록 중심 |
| 6 | data-centric AI 맥락으로 유지. Introduction의 구체적 기상 변수 사용 사례에서는 제외. 권호·article 정보를 보완 권장. | [논문](https://arxiv.org/pdf/2303.10158), 이전 관련 본문 확인 |
| 7 | 시차 날씨 특성을 이용한 소매 판매 연구로 적합. | [출판사](https://www.sciencedirect.com/science/article/pii/S2949863524000013), 초록 중심 |
| 8 | XGBoost 방법 출처로 유지. 일반적인 forecasting 우월성의 단독 근거는 아님. | [논문](https://arxiv.org/pdf/1603.02754), 이전 관련 본문 확인 |
| 9 | Gradient boosting 방법 출처로 유지. | [DOI](https://doi.org/10.1214/aos/1013203451), 서지·초록 확인, 전문 미확보 |
| 10 | scikit-learn 소프트웨어 출처로 유지. HGB의 구현·설정은 패키지 버전 및 실제 실험 설정을 별도 보고. | [JMLR](https://jmlr.org/papers/v12/pedregosa11a.html), 이전 본문 확인 |
| 11 | TabNet 자체 방법 및 attention 기반 중요도 출처로 유지. | [AAAI](https://doi.org/10.1609/aaai.v35i8.16826), 이전 관련 본문 확인 |
| 12 | RF 또는 permutation importance의 역사적 출처로 가능. 본 연구의 독립 열 교란을 동일한 방법으로 주장하지는 않는다. | [원문](https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf), 이전 관련 본문 확인 |
| 13 | MASE 출처로 적합. 본문 번호 수정도 반영됨. 실제 MASE 구현은 별도 수정 필요. | [저자 공개본](https://robjhyndman.com/papers/mase.pdf), 이전 본문 확인 |
| 14 | **81, 84–90**으로 수정. 현재 84–96은 오류. Related Work의 절제된 성능 비교 설명은 유지 가능. | [출판사](https://www.sciencedirect.com/science/article/pii/S1566253521002360), 이번 재확인 |
| 15 | **Journal of Business Research, 144, 844–853; DOI 10.1016/j.jbusres.2022.02.039**. 현재 권·페이지·DOI 오류. 출판사 저자명은 Thiago Cardoso이므로 이니셜도 T.로 맞춘다. | [출판사](https://www.sciencedirect.com/science/article/pii/S014829632200159X), 이번 서지·초록 재확인 |
| 16 | 제목과 유사한 연구는 저자 사이트에 있지만 정확한 전체 저자·출판정보·논문 DOI는 미확인. 현재 DOI는 식별정보가 불충분하므로 제출용 확정 보류. | [저자 사이트](https://praanav.in/), 서지 부분 확인, 전문 미확인 |
| 17 | 현재 SCSE 학회명·DOI는 잘못됨. **2022 6th SLAAI International Conference on Artificial Intelligence** 자료에 해당. 저자 ORCID의 DOI는 **10.1109/SLAAI-ICAI56923.2022.10002604**. 관련 주장에 대한 전문 검토는 남음. | [학회 목차](https://www.proceedings.com/content/067/067114webtoc.pdf), [저자 ORCID](https://orcid.org/0000-0002-3317-4811), 이전 확인 포함 |
| 18 | 집하 불확실성·배송 경로 운영 맥락으로 적합. 페이지 3022–3030 보완 가능. | [DOI](https://doi.org/10.1145/3589334.3645595), 이전 공개 원고 관련 부분 확인 |
| 19 | **IEEM이 아니라 SCSE 2022, 246–253**. 현재 DOI도 교체 필요. DOI 후보 10.1109/SCSE56529.2022.9905083은 이전 이차자료에서 발견했으나 이번에 IEEE 원문으로 확정하지 못했으므로 확정 서지로 취급하지 않음. | [학회 목차](https://www.proceedings.com/content/065/065781webtoc.pdf), 전문 미확인 |
| 20 | Grinsztajn 논문으로 교체 확인. 현재 DOI 10.52202/068431-0037도 해당 논문과 연결됨. 중간 규모 정형 데이터라는 한정 적절. | [공식 proceedings](https://papers.nips.cc/paper_files/paper/2022/hash/0378c7692da36807bdec87ab043cdadc-Abstract-Datasets_and_Benchmarks.html), 이전 관련 본문 확인 및 이번 DOI 재확인 |
| 21 | **전력 수요 연구**다. 음식 배달 및 다섯 기상 변수의 직접 근거로 쓰는 것은 부적절. 현재 DOI도 불완전. 식별 DOI 후보를 이전 검토에서 찾았지만 출판사 확인이 남아 있으므로 확정 보류. | 이전 검토 기록, 전문 미확인 |
| 22 | data-centric AI의 일반 배경으로 가능. [6]과 중복이라 선택적으로 유지. | [출판사](https://www.mdpi.com/2079-9292/13/11/2156), 이전 관련 본문 확인 |
| 23 | **Sharon Li, Su-In Lee 누락**. 저자 전체를 보완하고 페이지 1482–1485 추가. Workshop 소개 성격이므로 실증 근거로 사용하지 않음. | [저자 소속기관](https://experts.illinois.edu/en/publications/dcai-data-centric-artificial-intelligence/), 이번 서지·초록 확인 |
| 24 | **Article 4792**, 현재 1640 오류. **Robert Cep 누락**. 특성 설계 맥락은 적합하나 본 연구의 full-factorial 날씨 임계값 실험 근거는 아님. | [출판사](https://www.nature.com/articles/s41598-026-35197-y), 이번 서지 재확인·이전 관련 본문 확인 |
| 25 | **Engineering Proceedings, 18(1), 17; DOI 10.3390/engproc2022018017**. ACM SAC가 아님. **Markus Olhofer 누락**. | [출판사](https://www.mdpi.com/2673-4591/18/1/17), 이번 서지 재확인·이전 관련 본문 확인 |
| 26 | **Machine Learning with Applications, 24, 100922; DOI 10.1016/j.mlwa.2026.100922**. 현재 19·100278·DOI 오류. Lag/rolling 특성 구성의 관련 사례로 가능하나 본 연구의 정확한 lag 목록 출처는 아님. | [출판사](https://www.sciencedirect.com/science/article/pii/S2666827026000873), 이번 서지·초록 재확인 |
| 27 | Cerqueira, Torgo, Mozetič (2020)로 교체 확인. 서지 일치, 시간 의존성을 고려한 성능 평가 맥락에 적합. 70/15/15의 최적성이나 모든 CV의 부적합을 입증한 논문은 아님. | [출판사](https://link.springer.com/article/10.1007/s10994-020-05910-7), 이번 초록·서지 확인 |
| 28 | **2022, 226(1), 139–154; DOI 10.1016/j.jeconom.2020.10.009**. 현재 연도·권호·페이지·DOI 오류. 구조 변화 하 학습 창 선택 연구로, 단순 시간순 분할 문장은 [27]이 더 직접적. | [출판사](https://www.sciencedirect.com/science/article/pii/S0304407620304024), 이번 서지 재확인·이전 관련 본문 확인 |
| 29 | 표현 연구 맥락에 적합. NeurIPS 출판본으로 적었다면 arXiv DOI 대신 공식 proceedings 링크를 쓰면 출판 유형이 일치한다. | [공식 본문](https://papers.neurips.cc/paper_files/paper/2022/file/9e9f0ffc3d836836ca96cbf8fe14b105-Paper-Conference.pdf), 이전 관련 본문 확인 |
| 30 | **73(5), 937–954**로 수정. 현재 73(6), 1313–1329 오류. MASE 발명의 직접 출처는 [13], 지표 선택 논의는 [30]. | [저자 공개본](https://purehost.bath.ac.uk/ws/files/218369274/JORS_2021_Error_measures_post_print_.pdf), 이번 서지 재확인·이전 관련 부분 확인 |
| 31 | 중요도 해석의 한계에 적합. 합성 시계열 실험을 실제 도시 날씨의 실증 근거로 해석하지 않음. 권 18, article 13 보완 가능. | [출판사](https://link.springer.com/article/10.1007/s44427-026-00022-x), 이전 관련 본문 확인 |
| 32 | Rabanser로 교체 확인. 외생 날씨가 아닌 대상 시계열 입력·출력의 이산화라는 Related Work의 한정 적절. URL/DOI를 추가하면 접근 편의가 좋아짐. B39 full-factorial 근거에서는 제외 권장. | [원문](https://arxiv.org/pdf/2005.10111), 이전 관련 본문 확인 |

서지 오류가 확실한 [3,14,15,17,19,23,24,25,26,28,30]부터 고친다. [16,21]은 현재 정보로 확정하지 않는다. [19]는 학회·페이지 오류는 확인했지만 대체 DOI 확정은 별개다. 참고문헌을 32개 유지하기 위해 근거가 맞지 않는 위치에 억지로 배치하지 않는 편이 낫다.

## 4. 표·그림·편집 정리

- Table 3 누락, Table 5 중복. 번호와 본문 참조를 함께 수정한다.
- Table 2의 windy·cloudy 누락.
- Group importance 표 캡션 `under the raw-plus-binary weather`는 문장이 끝나지 않는다. `under the raw-plus-binary weather setting` 등으로 완성한다.
- Fig. 3을 Results로 이동하고 Fig. 4와 정보 중복을 줄인다.
- Fig. 1의 Validation ΔMAE는 구현 대조 후 수정한다.
- Fig. 5에 mean ± SD와 15 seeds를 명시한다.
- `Figure 4은` → `Figure 4는`, `Table 2. 는` → `Table 2는`, `seed에서raw`, `보인비율`, `seed에서선택` 등의 띄어쓰기 정리.
- `Fig.`/`Figure`, `raw_numeric`/`raw numeric`, `1-day`/`1 day`, `R2`/`R²` 등을 일관되게 사용한다.
- Word comments.xml에 이전 피드백이 남아 있다. 이는 본문 내용과 구분되는 검토 주석이며 제출본에서는 정리한다. 이번에 주석을 임의로 삭제하지 않았다.

## 5. 권장 수정 순서

1. 일 단위 날씨 표현과 기상 정보 이용 시점을 실제 구현에 맞춰 정의한다.
2. Pickup 임계값 첫 조합의 누락·seed 조건과 실험 간 XGBoost 기준값 차이를 해결한다.
3. 중요도 평가 집합·교란 방법을 확정하고 표의 Calendar 값과 해석을 수정한다.
4. 확인된 서지 오류 및 부적합한 본문 인용을 고친다.
5. 기본 성능 비교를 Results 앞에 배치하고 표 번호·RQ3 범위·Discussion·Conclusion을 정리한다.

현재 결과는 ‘날씨 표현의 효과가 과제·모델에 따라 달라진다’는 결론을 지지한다. 다만 ‘일별 0/1 입력의 효과’, ‘실제 예보 기반 사전 수요예측의 효과’, ‘모든 243개 조합의 동일 조건 검증’, ‘validation 중요도에 따른 독립 기여’라는 설명까지 지지하는 상태는 아니다.
