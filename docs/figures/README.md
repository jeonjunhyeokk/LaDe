# 논문 Figure

사용자 지정 기본 출력 형식은 **SVG**이다. HTML은 다이어그램 미리보기용으로 유지한다.

| 파일 | 내용 |
| --- | --- |
| [experiment-structure.svg](experiment-structure.svg) | 전체 실험 구조: 네 가지 날씨 표현, 주 실험과 후속 검증 |
| [dataset-preprocessing.svg](dataset-preprocessing.svg) | 이벤트 표부터 수요 시계열, 특성 표, 학습 입력까지의 변환 |

## 전처리 그림의 표기 기준

- 모든 예시 값은 설명용이다. 실제 관측값이나 전체 표본 수를 나타내지 않는다.
- 한 날짜의 1시간 과제를 예로 든다. Pickup과 Delivery는 별도로 처리한다.
- 예시 행보다 앞선 수요 이력이 충분히 존재한다고 가정하며 `…`는 생략한 값을 뜻한다.
- 공간 집계는 city–region이다. AOI를 제외한 입력에 대해 학습 코드는
  `aoi_id='all'` 상수 열을 추가한다.
- 원본 이벤트의 필수 값·시각을 확인하고 중복을 제거한 뒤 30분 수요를 집계한다.
  1시간·1일은 이를 합산한다. 각 지역의 최초~최종 시각 사이에서 빈 수요 행을 0으로 채운다.
- 과거 특성은 지역별로 계산한다. `lag`는 `shift(k)`, 이동평균은
  `shift(1).rolling(..., min_periods=1).mean()`이다. 현재 구간 수요는 이력 입력에서 제외한다.
- 30분 lag는 30·60·90·1440·10080분, rolling은 90·1440분이다.
  1시간 lag는 60·120·180·1440·10080분, rolling은 180·1440분이다.
  1일 lag는 1440·10080분이며 rolling은 사용하지 않는다.
- 시간별 날씨에서 0/1 상태를 만든 뒤 과제의 시간 간격으로 집계한다.
  강수는 합계, 기타 수치형 날씨는 평균, 이진 상태도 평균이다.
  따라서 일별 Binary 입력은 0/1 자체가 아니라 해당 상태의 시간 비율일 수 있다.
- 날씨는 `city + weather_bucket`으로 정확히 결합한다. 현재 코드에는 시간별 날씨를
  30분 간격으로 보간하거나 forward-fill하는 단계가 없다. 매칭되지 않은 날씨 행은
  공통 표본의 결측 제거 단계에서 제외되므로, 그림은 1시간 예시를 사용한다.
- 필수 이력 및 Raw·Binary 날씨가 모두 존재하는 동일 표본을 네 표현 조건에 사용한다.
  None 조건도 이 공통 표본을 사용한다.
- 목표 `y`는 해당 행의 `order_count`다. `datetime`은 분할용 키이며 X의 특성이 아니다.
- 고유 timestamp를 시간순으로 70/15/15 분할한다. 범주형 입력을 one-hot 인코딩하고
  검증·시험 열을 학습 열에 맞춘다. X의 열 수 p는 과제·날씨 표현·학습 범주에 따라 달라진다.

## 근거

- `src/lade_forecasting/demand.py`: `build_demand_table`
- `scripts/aggregate_demand_table.py`: 더 큰 시간 구간으로 수요 합산
- `scripts/train_xgboost_weather_ablation.py`: `expand_dense_grid`,
  `aggregate_weather_to_freq`, `split_by_time`
- `scripts/train_calendar_weather_ablation.py`: `add_history_features`
- `scripts/build_weather_features.py`: `add_binary_features`
- `scripts/train_weather_binary_hypothesis.py`: `prepare_data`, `encode_split`, `run`
- `scripts/run_weather_future_matrix.sh`: 과제별 lag 및 rolling 설정

SVG는 텍스트를 편집 가능한 형태로 보존한다. 웹 글꼴을 불러오지 않는 편집기에서는
지정한 로컬 대체 글꼴을 사용하므로 글자 모양이 달라질 수 있다.
