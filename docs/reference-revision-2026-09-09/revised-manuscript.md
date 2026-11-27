도시 물류 수요예측에서 날씨 표현 방식의 영향 분석

LaDe Pickup/Delivery Demand를 중심으로

초록

본 연구는 도시 물류 수요예측에서 원시 수치형 날씨 표현과 임계값으로 구성한 날씨 상태 표현이 예측 성능과 특성 활용 양상에 미치는 영향을 분석한다. 날씨 상태 표현은 시간별 기상값을 여섯 개의 0/1 지표로 변환하고, 일 단위에서는 각 지표의 평균을 사용하여 해당 상태가 나타난 시간의 비율을 나타낸다. LaDe의 집하와 배송 완료 건수를 분리하여 30분, 1시간, 1일 단위로 집계하고, 날씨 미사용, 원시 수치형, 이진 지표 기반 표현, 두 표현의 결합을 동일한 표본과 시간순 분할 조건에서 비교하였다. 대상 구간의 과거 기상 자료를 결합한 분석이므로 실제 예보를 이용한 사전 예측의 성능과는 구분된다. XGBoost와 HGB의 실험에서 집하의 일 단위 예측은 이진 지표 기반 표현을 사용할 때 원시 수치형 표현보다 두 모델 평균 MAE가 0.82 낮았다. 다만 날씨 미사용 기준선보다 낮은 MAE는 XGBoost에서만 확인되었으며, 배송과 짧은 시간 단위에서는 효과가 일관되지 않았다. 임계값 민감도와 그룹 순열 중요도, TabNet의 보조 분석을 함께 검토한 결과, 날씨 표현의 효과는 수요 유형과 시간 단위, 모델에 따라 달라졌다. 이러한 결과는 날씨 상태의 요약 방식이 특정 조건에서 유용할 수 있지만, 그 효과를 모든 수요예측 과제에 일반화하기는 어렵다는 점을 보여준다.

주요어: 도시 물류, 수요예측, 날씨 표현, 이진 지표, 시간 집계, 특성 중요도, LaDe

1. Introduction

라스트마일 배송과 주문형 음식 배달에서 수요예측은 기사 배치와 지역별 처리 용량 계획을 뒷받침한다 [2,15]. 지역과 시간에 따라 달라지는 수요를 예측하려면 공간적 차이와 과거 수요의 반복성을 함께 고려해야 한다. 기존 도시 배송 수요예측 연구는 시공간 의존성, 간헐적 수요, 계절성 등을 다뤄 왔다 [2,3]. 택배 물류의 집하와 배송은 서로 다른 작업 과정이며, 예정된 배송과 불확실한 집하 요청을 함께 고려하는 경로 계획 문제도 연구되어 왔다 [18]. 따라서 두 작업의 수요를 구분하여 예측 조건에 따른 차이를 검토할 필요가 있다. 날씨 정보는 전자상거래와 소매 판매 예측에도 활용되어 왔으며 [4,5,7], 수치형 변수뿐 아니라 날씨 상태 지표와 시차 특성을 사용하는 방법도 검토되었다 [2]. 본 연구는 이러한 논의를 도시 물류 데이터에서 날씨 표현을 통제 비교하는 문제로 구체화한다.

본 연구는 동일한 시간별 기상 자료를 어떤 형태로 모델에 제공하는지에 주목한다. 원시 수치형 표현은 기온이나 강수량의 크기를 사용하고, 이진 지표 기반 표현은 강수 여부나 고온 여부와 같은 상태를 명시한다. 일 단위에서는 원시 기상값의 평균·합계와 시간별 상태 지표의 평균을 각각 사용한다. 후자는 하루의 0/1 상태가 아니라 해당 상태가 나타난 시간의 비율이다. 이러한 변환은 특정 날씨 상태를 명시하는 장점이 있지만 세부 수치의 변화를 잃을 수 있으며, 일 단위에서는 시간적 요약 방식도 함께 바뀐다. 따라서 두 표현 중 어느 쪽이 예측에 유리한지는 실제 데이터에서 확인해야 한다. 집하와 배송의 작업 특성 및 수요 집계 간격에 따라서도 효과가 달라질 수 있으므로 한 과제의 결과만으로 일반화하기는 어렵다. 과거 수요와 달력, 지역 정보가 함께 입력되는 상황에서 날씨 특성이 어느 정도 활용되는지 살펴보기 위해 성능 비교와 특성 중요도 분석을 함께 수행한다.

이를 위해 LaDe 데이터셋 [1]의 집하와 배송 완료 이벤트를 지역별 30분, 1시간, 1일 건수로 변환하고, 날씨 미사용, 원시 수치형, 이진 지표 기반 표현, 두 표현의 결합을 비교한다. 여기서 시간 단위는 수요의 집계 간격을 의미한다. 기상 입력은 대상 구간의 과거 기상 자료이므로 실제 예측 발행 시점에 확보한 예보를 사용한 실험은 아니다. 이러한 조건에서 날씨 표현의 예측 효과와 과제별 차이, 모델의 특성 활용 양상을 검토하고자 다음 세 가지 연구 질문을 설정한다.

RQ1: 동일한 표본, 시간순 데이터 분할, 모델 조건에서 이진 지표 기반 날씨 표현은 원시 수치형 표현보다 예측 오차를 줄이는가?

RQ2: 날씨 표현에 따른 성능 차이는 집하와 배송, 그리고 30분·1시간·1일의 수요 집계 간격에 따라 어떻게 달라지는가?

RQ3: 날씨 특성은 과거 수요, 달력, 지역 식별 정보와 비교하여 모델 내에서 어느 정도 활용되며, 집하의 일 단위 예측에서 트리 기반 모델과 TabNet의 특성 중요도는 어떤 공통점과 차이를 보이는가?

본 연구는 날씨의 포함 여부와 표현 변환의 효과를 구분하고, 집하·배송 및 시간 단위별 비교로 그 적용 범위를 검토한다. 일 단위 과제에서는 임계값 조합에 따른 성능 변화를 평가하여 단일 규칙에 대한 의존도를 확인한다. 그룹 순열 중요도와 TabNet의 특성 중요도는 성능 비교를 보완하는 근거로 사용한다. 분석의 목적은 새로운 예측 모델이나 날씨의 인과효과를 제시하는 데 있지 않으며, 동일한 기상 원자료를 수치형 요약과 상태 기반 요약으로 제공했을 때 나타나는 조건별 차이를 실증적으로 확인하는 데 있다.

2. Related Work

라스트마일 배송과 주문형 음식 배달에서 수요예측은 기사 배치와 지역별 처리 용량 계획에 필요한 정보를 제공한다 [2,15]. Hess et al.은 음식 배달 플랫폼의 격자 단위 단기 수요예측을 다루면서 간헐적 수요와 일중·주중 계절성이 모델의 평가와 선택에 미치는 영향을 분석하였다 [2]. Yu et al.은 음식 배달의 발송 수요와 수취 수요를 구분하고 공간 및 시간 의존성을 학습하는 attention-based ConvLSTM을 적용하였다 [3]. 택배 물류에서도 집하와 배송은 서로 다른 작업 과정에 해당한다. LaDe는 두 작업의 이벤트 정보를 구분하여 제공하며 [1], Yan et al.은 예정된 배송과 불확실한 집하 요청을 함께 고려하는 경로 계획 문제를 다루었다 [18]. 이러한 작업 차이는 두 수요를 구분하여 날씨 표현의 효과를 평가할 필요성을 뒷받침한다.

수요예측에 날씨 정보를 활용하는 연구는 여러 분야에서 이어져 왔다. Steinker et al.은 전자상거래의 판매 예측과 인력 계획에서 날씨 정보의 활용 가치를 분석하였고 [4], Verstraete et al.은 소매 판매에 대한 날씨 영향을 반영한 예측 방법을 제안하였다 [5]. Chan and Wahab은 시차를 적용한 날씨 특성과 머신러닝을 결합하여 판매 예측에 대한 기여를 평가하였다 [7]. 음식 배달 수요를 연구한 Hess et al.도 수치형 기상 변수, 날씨 상태 지표, 시차 특성을 검토했으나 외부 정보를 추가한 실험에서 예측 정확도의 개선을 확인하지 못하였다 [2]. 이처럼 날씨 정보의 효과는 예측 대상과 데이터 조건에 따라 달라지므로, 포함 여부와 함께 입력 특성의 구성 및 표현 방식도 검토할 필요가 있다.

입력 표현의 비교는 데이터 품질과 표현의 체계적인 개선을 강조하는 데이터 중심 인공지능(data-centric AI)의 관점과 연결된다 [6,20,21]. 수요예측 분야에서 Nathan et al.은 간헐적 수요의 발생 여부와 크기를 반영한 특성 설계의 효과를 분석하였으며 [22], Wang et al.은 시계열 특성 추출과 입력 구간 선택을 결합하여 다단계 예측 성능을 평가하였다 [23]. 소매 판매 연구에서도 lag와 rolling 통계를 이용한 특성 구성이 활용되었다 [24]. 수치 자료의 표현 자체를 바꾸는 연구도 있다. Rabanser et al.은 신경망 기반 확률적 시계열 예측에서 예측 대상 시계열의 입력·출력 표현을 이산화하는 방법을 비교하고 여러 조건에서 정규화된 실수값 표현보다 우수한 성능을 보고하였다 [30]. Gorishniy et al.은 정형 데이터의 수치형 특성에 임베딩을 적용하여 신경망의 성능을 개선하였다 [27]. 이들 연구는 표현 방식이 학습 결과에 영향을 준다는 근거를 제공하지만, 대상 시계열의 이산화나 수치형 임베딩은 외생변수인 날씨의 임계값 변환 및 시간 집계와 구분된다. 따라서 본 연구가 다루는 날씨 표현의 효과는 별도로 검증해야 한다.

정형 데이터의 예측 모델로는 gradient boosting 계열이 널리 활용된다 [8,9]. Shwartz-Ziv and Armon은 정형 데이터 벤치마크에서 XGBoost와 여러 딥러닝 모델을 비교하여 XGBoost의 경쟁력 있는 성능과 튜닝 비용 측면의 이점을 보고하였다 [14]. Grinsztajn et al.은 45개 데이터셋을 대상으로 한 비교에서 중간 규모 정형 데이터에 대한 트리 기반 모델의 강점을 확인하고 이를 데이터 특성과 모델의 귀납적 편향으로 설명하였다 [19]. TabNet은 순차적 어텐션으로 특성을 선택하고 그 활용 양상을 해석할 수 있는 신경망 모델을 제안하였다 [11]. 다만 특성 중요도만으로 해당 입력의 독립적인 예측 기여를 판단하기는 어렵다. Kuti-Kreszács et al.은 여러 시계열을 함께 학습하는 트리 기반 예측 모델에서 자기상관과 시계열 간 척도 차이가 전역 특성 중요도 해석에 미치는 영향을 분석하였다 [29]. 본 연구도 원시 기상 자료와 그 파생 특성 사이의 정보 중복을 고려하여 중요도를 성능 비교의 보조 지표로 해석한다.

본 연구는 동일한 시간별 기상 자료를 수치형 변수와 임계값 기반 상태 지표로 제공할 때 나타나는 차이를 평가한다. 집하와 배송을 분리하고 30분, 1시간, 1일 단위에서 네 가지 날씨 표현을 동일한 표본·모델·시간순 분할 조건으로 비교한다. XGBoost와 HistGradientBoostingRegressor(HGB)를 주된 모델로 사용하고, 일 단위 임계값 민감도와 그룹 순열 중요도를 분석한다. TabNet은 집하의 일 단위 과제에 적용하여 seed별 성능 변동과 특성 활용 양상을 보조적으로 검토한다.

3. Experimental Design

Fig. 1은 날씨 표현의 영향을 평가하기 위한 전체 실험 설계를 보여준다. 집하와 배송을 각각 30분, 1시간, 1일 단위의 과제로 구성하고 동일한 표본과 시간순 분할 조건에서 네 가지 표현을 비교하였다. 주 분석은 XGBoost와 HGB의 test 성능을 비교하며, 일 단위에서는 임계값 민감도와 그룹 순열 중요도를 추가로 평가한다. TabNet은 집하의 일 단위 과제에 적용하여 seed별 성능 변동과 모델 내 중요도를 분석한다. 모든 날씨 입력은 과거 기상 자료를 이용해 구성하였다.

Fig. 1. Experimental framework for comparing weather representations using historical weather data.

3.1 Dataset and Prediction Tasks

본 연구는 LaDe 데이터셋 [1]의 집하와 배송 이벤트를 별도의 지역별 수요 시계열로 변환하였다. 집하 건수는 pickup_time, 배송 건수는 delivery_time을 기준으로 집계하였다. 이 목표값은 고객의 주문 발생량이 아니라 해당 시각에 기록된 집하·배송 완료 건수이다. 원본 집하 이벤트는 2020-05-01 07:32부터 2020-10-31 23:01까지, 배송 이벤트는 2020-01-11 19:20부터 2020-12-31 21:03까지 분포한다. 분석은 두 자료에 시간별 기상 정보를 결합할 수 있는 2020년 5월부터 10월까지를 대상으로 한다. 원본 이벤트를 order_id, city, region_id, 이벤트 시각에 따라 정리하고, 시각을 30분 bucket으로 내림하여 city–region–time별 건수를 계산하였다. 이후 1시간 및 1일 단위로 다시 합산하였다. AOI 수준의 희소성을 줄이기 위해 AOI는 집계 key에서 제외하였다.

각 city–region 시계열의 첫 관측과 마지막 관측 사이에 규칙적인 시간 격자를 생성하고 비어 있는 구간의 건수를 0으로 채웠다. 30분 과제는 30, 60, 90, 1440, 10080분 lag와 90, 1440분 rolling mean을 사용하고, 1시간 과제는 60, 120, 180, 1440, 10080분 lag와 180, 1440분 rolling mean을 사용하였다. 일 단위 과제는 1일·7일 lag만 사용하였다. Rolling mean은 목표 구간의 건수가 포함되지 않도록 한 구간 이전으로 이동한 뒤 계산하였다. 과거 수요 특성과 날씨 특성이 모두 존재하는 공통 표본을 네 가지 표현에 동일하게 적용하였다. 검증·테스트 구간의 lag는 해당 시점 이전에 관측된 실제 수요로 갱신하므로, 여러 미래 구간의 예측값을 재귀적으로 입력하는 평가와는 다르다.

집하의 최종 입력은 history 결측 제거 후 2020-05-08부터 시작하고, 배송은 기상 자료의 범위에 따라 2020-05-01부터 시작한다. 일 단위 집하의 training/validation/test 기간은 각각 05-08–09-07, 09-08–10-04, 10-05–10-31이며 행 수는 15,646/3,645/3,644이다. 배송의 일 단위는 각각 05-01–09-05, 09-06–10-03, 10-04–10-31이며 19,540/4,619/4,630행이다. 모든 날짜는 2020년을 의미한다.

30분·1시간 과제도 각 과제의 고유 timestamp에 같은 분할 비율을 적용하였다. 집하 30분의 validation과 test 시작은 각각 09-08 23:30, 10-05 11:30이고, 집하 1시간은 09-08 23:00, 10-05 11:00이다. 배송 30분은 09-06 19:00, 10-04 09:30이며 배송 1시간은 09-06 19:00, 10-04 09:00이다. 경계 timestamp는 뒤 구간에 포함한다. Training/validation/test 행 수는 집하 30분 754,637/171,720/170,522, 집하 1시간 377,281/85,860/85,363, 배송 30분 940,725/218,546/218,491, 배송 1시간 470,398/109,190/109,344이다.

Fig. 2는 이벤트 자료를 모델 입력과 목표값으로 구성하는 과정을 보여준다. 달력 및 과거 수요 특성을 생성한 뒤 도시와 시간 bucket으로 날씨를 결합하였다. 날씨 지표는 시간별 자료에서 생성한 후 과제의 시간 단위에 맞춰 집계한다. 공통 표본의 각 행은 특정 지역과 시간 구간에 대응하며 해당 구간의 완료 건수를 목표값으로 사용한다. 고유 timestamp를 기준으로 앞 70%를 training, 다음 15%를 validation, 마지막 15%를 test로 나누어 시간 순서를 보존하였다 [25]. 시간순 분할은 학습 구간 이후의 평가를 위한 설정이며, 대상 구간의 기상 정보가 예측 발행 시점에 이용 가능했음을 뜻하지는 않는다.

Fig. 2. Dataset construction and preprocessing pipeline.

Table 1은 원자료의 규모와 공간 범위, 과제별 최종 모델링 행 수를 정리한다. 공간 범위의 AOI 수는 원자료의 특성이며 모델은 도시·지역 단위로 구성하였다. 분석 도시는 Chongqing, Hangzhou, Jilin, Shanghai, Yantai이다. 기상 자료는 Open-Meteo Historical Weather API [16]에서 확보한 시간별 기온, 강수량, 상대습도, 풍속, 운량을 사용하였다. 이 서비스는 재분석 등으로 구성한 과거 기상 자료를 제공하며, 실제 예측 시점의 예보 이력과는 구분된다. 도시 대표 좌표의 위도·경도는 각각 (29.58537, 106.52157), (30.27159, 120.16345), (43.82506, 126.56733), (31.22920, 121.48249), (37.51836, 121.25829)이고 시간대는 Asia/Shanghai이다. 30분 과제에서는 같은 시간의 두 구간에 동일한 시간별 날씨를 연결하고, 일 단위에서는 강수량을 합산하며 나머지 수치형 변수와 상태 지표를 평균하였다.

| Target | Aggregationintervals | Eventtimestamp | Raw events | Source spatialcoverage | Final modelingrows |
| --- | --- | --- | --- | --- | --- |
| Pickup | 30 min / 1 h / 1 day | pickup_time | 6,136,147 | 5 cities; 135 regions;24,536 AOIs | 1,096,879 /548,504 / 22,935 |
| Delivery | 30 min / 1 h / 1 day | delivery_time | 4,514,661 | 5 cities; 168 regions;60,150 AOIs | 1,377,762 /688,932 / 28,789 |

Table 1. Dataset size and prediction tasks. Modeling rows are listed for 30 min / 1 h / 1 day; AOI counts describe the source data.

3.2 Feature Representation Settings

모델 입력은 수요 이력, 달력, 지역 식별 정보, 날씨 특성으로 구성하였다. 수요 이력은 앞 절의 lag와 rolling mean을 사용한다. 달력에는 시각, 요일, 일자, 월, 주말 여부와 중국의 공휴일·조정 근무일·공식 비근무일을 반영하였다. 공휴일 관련 입력에는 구간별 일수와 비율, 가장 가까운 공휴일까지의 거리, 공휴일 전후 3일 여부가 포함된다. 공간적 차이는 city와 region_id로 나타낸다. 구현상 aoi_id='all'이라는 상수 열이 존재하지만 AOI 간 정보를 제공하지 않는다. 범주형 변수는 one-hot으로 인코딩하고 validation과 test의 열을 training의 열에 맞추었다. 날씨 미사용(none)은 이러한 공통 입력만 사용하는 기준선이며, raw numeric은 다섯 수치형 기상 변수를 추가한다. Binary는 여섯 시간별 상태 지표에서 파생한 특성을 사용하고, raw plus binary는 두 표현을 함께 입력한다.

Table 2는 시간별 날씨 상태 지표의 정의를 보여준다. 시간별 강수량이 0 mm보다 크면 rainy, 5 mm 이상이면 heavy rain으로 정의하였다. 기온은 30°C 초과, 상대습도는 80% 이상, 풍속은 20 km/h 이상, 운량은 80% 이상일 때 각각 hot, humid, windy, cloudy를 1로 부호화하였다. 이 임계값은 소비자 행동이나 작업량이 실제로 바뀌는 인과적 경계 또는 공식 기상 경보 기준을 뜻하지 않는다. 동일한 실험 조건에서 수치형 표현과 비교하기 위한 상태 구분 규칙이다.

| Hourly indicator | Raw variable | Rule | State |
| --- | --- | --- | --- |
| is_rainy | Precipitation | > 0 mm (hourly) | 강수 |
| is_heavy_rain | Precipitation | ≥ 5 mm (hourly) | 강한 강수 |
| is_hot | Temperature | > 30°C | 고온 |
| is_humid | Relative humidity | ≥ 80% | 고습 |
| is_windy | Wind speed | ≥ 20 km/h | 강풍 |
| is_cloudy | Cloud cover | ≥ 80% | 높은 운량 |

Table 2. Threshold rules applied to hourly weather values before temporal aggregation.

30분 및 1시간 과제에서 binary 입력은 0/1 값을 유지한다. 일 단위에서는 시간별 지표를 평균하므로 0과 1 사이의 상태 비율이 된다. 예를 들어 24개 시간 중 6개 시간의 기온이 30°C를 초과하면 일별 is_hot은 0.25이다. 따라서 본문의 binary는 시간별 이진 지표에서 파생한 표현을 가리킨다. 일별 raw와 binary의 비교에는 평균·합계와 상태 비율이라는 요약 방식의 차이도 포함된다. 임계값 선택의 영향을 평가하기 위해 강한 비, 고온, 고습, 강풍, 높은 운량의 기준을 각각 세 수준으로 바꾼 3⁵=243개 조합을 구성하고 집하·배송의 일 단위 과제에서 비교하였다. Rainy의 강수량 > 0 mm 규칙은 고정하였다.

3.3 Models, Metrics, and Interpretation Protocol

주 분석에는 XGBoost [8]와 scikit-learn의 HistGradientBoostingRegressor(HGB) [9,10,17]를 사용하였다. 각 모델의 설정을 날씨 표현 간 동일하게 유지하고 seed 42, 7, 2024를 적용하였다. XGBoost는 300개 트리, 최대 깊이 6, 학습률 0.05, 행·열 표본 비율 각각 0.9, 제곱오차 목적함수를 사용하였다. HGB는 최대 250회 반복, 학습률 0.05, 최대 잎 노드 31, L2 규제 0을 사용하였으며 early stopping은 기본값 auto로 training 자료의 내부 검증 부분집합에 적용하였다. 외부 validation과 test는 시간순 분할을 유지하였다. 기본 비교는 2개 수요 유형 × 3개 시간 단위 × 2개 모델 × 4개 표현 × 3개 seed의 144회 학습으로 구성된다. 일 단위 기준 성능과 XGBoost의 임계값 비교는 Python 3.12.2, NumPy 1.26.4, pandas 2.2.1, scikit-learn 1.8.0, XGBoost 3.2.0 환경에서 재현하였다. HGB의 임계값 결과는 동일한 설정의 기존 3-seed 결과를 사용하되 누락된 첫 조합을 보완하고 양 끝 조합과 기본 규칙을 재실행하여 기준값 및 결과의 일치를 확인하였다.

평가의 주 지표는 MAE와 WAPE이다. MAE는 건수 단위의 평균 절대오차이며, WAPE는 전체 절대오차 합을 전체 실제 건수 합으로 나눈 값에 100을 곱하였다. 개별 시계열·구간에 0이 포함되는 수요에서는 오차 지표의 분모와 집계 방식에 주의해야 한다 [13,28]. 본 연구는 모든 평가 행을 합친 MAE와 WAPE를 사용하며, 같은 표본에서 두 지표의 모델 순위는 동일하다. 두 지표는 독립적인 성능 검증이 아니라 절대오차와 전체 수요량 대비 오차를 각각 전달한다. Fig. 3은 MAE의 절대값을, Fig. 4는 none 대비 WAPE 차이를 퍼센트포인트(p.p.)로 표시한다. RMSE, R², Bias는 보조 결과로 보관하되 본문의 비교 결론은 MAE를 기준으로 한다.

4. Results

날씨 표현의 효과는 수요 유형, 집계 간격, 모델에 따라 달랐다. 본 장에서는 기본 표현 비교를 먼저 제시하고, 일 단위 임계값 민감도, 그룹 순열 중요도, TabNet 분석을 차례로 검토한다. Binary가 raw보다 낮은 오차를 보이는 것과 none보다 낮은 오차를 보이는 것을 구분하여 표현 변환의 상대적 이점과 날씨 추가의 효과를 각각 평가하였다.

4.1 Performance across Targets and Aggregation Intervals

Table 3과 Fig. 3은 네 가지 표현의 MAE를 보여준다. Binary−raw MAE가 음수이면 binary가 raw보다 우수하다. 작은 차이의 방향만으로 실질적인 개선을 단정하지 않으며, none 대비 결과도 함께 확인하였다. 집하의 일 단위에서 binary의 평균 MAE는 HGB 28.082, XGBoost 28.120으로 raw의 28.279, 29.558보다 각각 0.197, 1.438 낮았다. 두 모델 평균 개선은 0.817이다. 그러나 HGB에서는 none의 MAE 27.893보다 오차가 컸고 XGBoost에서는 none의 28.488보다 낮았다. 따라서 raw 대비 이점이 두 모델에서 확인되더라도 날씨 추가의 이점까지 일관되게 확인된 것은 아니다.

| Target | Interval | Model | NoneMAE | RawMAE | BinaryMAE | Raw + binaryMAE |
| --- | --- | --- | --- | --- | --- | --- |
| Pickup | 30 min | HGB | 1.3242 | 1.3278 | 1.3275 | 1.3278 |
| Pickup | 30 min | XGBoost | 1.3191 | 1.3203 | 1.3201 | 1.3224 |
| Pickup | 1 h | HGB | 2.2752 | 2.2709 | 2.2806 | 2.2740 |
| Pickup | 1 h | XGBoost | 2.2663 | 2.2612 | 2.2739 | 2.2642 |
| Pickup | 1 day | HGB | 27.8930 | 28.2789 | 28.0824 | 28.5782 |
| Pickup | 1 day | XGBoost | 28.4877 | 29.5578 | 28.1202 | 29.7071 |
| Delivery | 30 min | HGB | 1.5356 | 1.5363 | 1.5345 | 1.5363 |
| Delivery | 30 min | XGBoost | 1.5308 | 1.5322 | 1.5316 | 1.5343 |
| Delivery | 1 h | HGB | 2.9808 | 2.9918 | 2.9842 | 2.9946 |
| Delivery | 1 h | XGBoost | 2.9877 | 2.9857 | 2.9853 | 2.9915 |
| Delivery | 1 day | HGB | 35.9462 | 35.4469 | 36.0662 | 35.7960 |
| Delivery | 1 day | XGBoost | 36.0257 | 36.7460 | 36.3696 | 36.9564 |

Table 3. Test MAE averaged over seeds 42, 7, and 2024 for the four weather representations.



Fig. 3. MAE of the four weather representations across targets and aggregation intervals, averaged over three seeds.

Fig. 4는 각 표현의 WAPE가 날씨 미사용 기준선에서 얼마나 달라졌는지 보여준다. 음수는 오차 감소를 뜻한다. 집하의 일 단위에서 binary의 변화는 HGB +0.068 p.p., XGBoost −0.133 p.p.로 모델별 방향이 다르다. 배송의 일 단위에서는 binary가 HGB와 XGBoost 모두 none보다 높은 WAPE를 기록하였다. Raw에 비해 좋아지는 경우에도 날씨 미사용보다 유리하지 않을 수 있음을 보여준다.



Fig. 4. WAPE differences from the no-weather baseline by target, aggregation interval, and model (percentage points).

짧은 시간 단위에서도 특정 표현의 일관된 우위는 나타나지 않았다. 집하의 30분 단위에서는 binary가 raw보다 낮은 MAE를 보였지만 두 모델 평균 차이는 약 0.0003건으로 작았고, 두 모델 모두 none보다 오차가 컸다. 집하의 1시간 단위에서는 binary가 raw보다 불리하였다. 배송의 30분과 1시간 단위에서는 binary가 raw보다 유리했으나 평균 MAE 차이는 각각 약 0.0012건과 0.0040건이었다. 이 차이만으로 실제 배차나 처리 용량 계획의 개선을 주장할 수는 없다. 기본 비교는 날씨 표현의 효과가 과제와 모델에 따라 달라진다는 점을 보여준다.

4.2 Threshold Sensitivity of Binary Weather Indicators

집하의 일 단위에서 관찰된 binary−raw 차이가 단일 임계값에만 의존하는지 확인하기 위해 Table 4의 후보값으로 full-factorial 비교를 수행하였다. 두 수요 유형과 두 모델에서 각각 243개 조합을 평가하고 모든 조합에 seed 42, 7, 2024를 적용하였다. 임계값에 따라 변하지 않는 raw 기준값은 같은 수요 유형·모델·seed의 고정된 비교값으로 사용하였다. 각 조합의 binary MAE를 seed에 걸쳐 평균한 뒤 raw 평균 MAE와 비교하였다. 최상의 조합을 test 결과로 선택해 별도의 일반화 성능으로 보고하지 않고, 미리 정한 grid 전체의 분포를 제시한다.

| Hourly indicator | Threshold candidates |
| --- | --- |
| Heavy rain | 3, 5, 8 mm (hourly) |
| Hot | 28, 30, 32°C |
| Humid | 75, 80, 85% |
| Windy | 15, 20, 25 km/h |
| Cloudy | 70, 80, 90% |

Table 4. Hourly threshold candidates for the full-factorial sensitivity analysis.

Table 5는 일 단위 임계값 비교 결과를 정리한다. Runs는 서로 다른 임계값 조합 수이며 학습 횟수나 seed 수가 아니다. Binary over raw는 세 seed 평균 MAE가 raw보다 낮은 조합의 비율이다. ΔMAE는 binary−raw MAE로 정의하며 음수일수록 binary에 유리하다. 이 비율은 해당 grid와 평가 기간 안의 결과이며 통계적 유의확률이나 다른 기간에서의 재현 확률을 뜻하지 않는다.

| Target | Model | Runs | Binaryover raw | MeanΔMAE | MedianΔMAE | Best / WorstΔMAE |
| --- | --- | --- | --- | --- | --- | --- |
| Pickup | HGB | 243 | 96.7% | -0.462 | -0.461 | -1.038 / +0.107 |
| Pickup | XGBoost | 243 | 100.0% | -1.497 | -1.499 | -2.016 / -0.818 |
| Delivery | HGB | 243 | 15.6% | +0.306 | +0.272 | -0.401 / +1.370 |
| Delivery | XGBoost | 243 | 97.9% | -0.757 | -0.806 | -1.707 / +0.294 |

Table 5. Daily threshold sensitivity; each combination is evaluated with three seeds.

집하의 일 단위에서는 HGB의 96.7% 조합과 XGBoost의 100.0% 조합에서 binary가 raw보다 낮은 평균 MAE를 보였다. 평균 ΔMAE는 각각 -0.462, -1.497이었다. HGB에서 불리했던 8개 조합은 모두 고온 기준 30°C와 운량 기준 90%를 포함했으며 가장 큰 악화는 0.107이었다. 따라서 집하의 일 단위에서 관찰된 방향은 정해진 후보 grid 전반에서 대체로 유지되었다. 배송에서는 모델별 차이가 컸다. HGB의 15.6% 조합과 XGBoost의 97.9% 조합에서 binary가 raw보다 낮은 MAE를 보였으며, 평균 ΔMAE는 각각 +0.306, -0.757이었다. XGBoost에서도 5개 조합은 raw보다 불리하였고 최대 ΔMAE는 +0.294이었다. 배송에 대한 결과는 binary의 우위를 모든 모델과 임계값에 일반화할 수 없음을 보여준다.

4.3 Group Permutation Importance

일 단위에서 모델이 어떤 입력군을 활용하는지 살펴보기 위해 raw plus binary 모델의 test 자료에 그룹 순열 중요도를 계산하였다 [12,29]. 수요 이력, 지역 식별 정보, 달력, 원시 날씨, 이진 지표 기반 날씨를 각각 하나의 그룹으로 묶었다. 한 그룹의 모든 열에 동일한 행 순열을 적용하여 그룹 내부의 열 간 관계와 one-hot 조합을 보존하고, 나머지 그룹은 고정하였다. 각 모델·seed에서 20회 반복한 뒤 교란 후 MAE에서 원래 MAE를 뺀 값을 평균하였다. 이 교란은 그룹 내부 구조를 보존하지만 시간·지역 및 다른 그룹과의 의존성까지 보존하는 조건부 중요도는 아니다.

Table 6은 각 seed의 평균 중요도를 다시 세 seed에 걸쳐 평균한 결과이다. 양수는 해당 그룹을 교란했을 때 test MAE가 증가했음을 뜻하며, 음수는 교란 후 오차가 감소했음을 뜻한다. 어느 쪽도 변수의 인과효과나 독립적인 정보량을 직접 나타내지는 않는다. 모든 수요 유형과 모델에서 수요 이력 그룹의 중요도가 가장 컸다.

집하의 일 단위 XGBoost에서 binary weather 그룹의 평균 중요도는 0.216으로 양수였다. 이는 해당 그룹을 교란했을 때 test MAE가 증가했음을 뜻한다. 다만 수요 이력의 198.865보다 훨씬 작았으며, HGB의 binary weather 중요도는 -0.019이었다. 배송에서는 두 모델 모두 binary와 raw weather 그룹의 평균 중요도가 음수였다. 이 결과만으로 날씨가 해롭다고 판단할 수는 없지만, 모든 조건에서 일관된 양의 중요도가 확인된 것도 아니다. 또한 평균값의 작은 부호 차이는 통계적 유의성을 의미하지 않는다.

| Target | Model | History | CategoricalID | Calendar | Binary-derivedweather | Raw numericweather |
| --- | --- | --- | --- | --- | --- | --- |
| Pickup 1 day | HGB | 201.725 | 0.697 | 1.107 | -0.019 | -0.405 |
| Pickup 1 day | XGBoost | 198.865 | 2.603 | 1.729 | 0.216 | -0.288 |
| Delivery 1 day | HGB | 103.010 | 0.336 | -0.089 | -0.132 | -0.501 |
| Delivery 1 day | XGBoost | 98.730 | 0.378 | 0.478 | -0.251 | -0.677 |

Table 6. Joint group permutation importance on the test set for daily raw-plus-binary models; mean MAE increase over 20 permutations and three seeds.

이 결과는 학습된 모델이 수요 이력에 크게 의존하며 날씨 특성의 활용 정도는 조건에 따라 달라진다는 점을 보여준다. Raw와 binary는 같은 시간별 기상 자료에서 파생되므로 정보를 공유한다. 따라서 한 날씨 그룹의 낮은 중요도를 날씨 전체의 무용성으로 해석하거나, 양의 중요도를 다른 입력으로 설명할 수 없는 정보의 존재로 해석하지 않는다. 표현을 추가·제외한 성능 비교를 주된 근거로 삼고 중요도는 모델의 활용 양상을 설명하는 데 사용한다.

4.4 TabNet Stability and Feature Importance

TabNet [11]은 트리 기반 모델 외에서도 날씨 표현에 따른 차이를 살펴보기 위한 보조 분석으로 사용하였다. 집하의 일 단위 과제에서 15개 seed와 네 가지 표현을 비교하였다. Seed는 1–10, 42, 2024, 3407, 777, 1004이며 총 60회 학습하였다. Training에서 적합한 StandardScaler를 validation과 test에 적용하고, n_d=n_a=16, n_steps=4, gamma=1.3, lambda_sparse=10⁻⁴, 학습률 0.02, 최대 150 epochs, patience 25, batch size 2048, virtual batch size 256을 사용하였다. Early stopping은 시간순으로 분리한 validation 자료에서 수행하였다. 이 보조 결과는 기존 15-seed 실험의 저장값을 사용하였다.

Table 7은 TabNet의 seed 평균 성능을 보여준다. Binary의 평균 MAE는 29.770, WAPE는 10.743%로 네 가지 표현 중 가장 낮았다. 다만 평균값만으로 seed에 따른 안정성까지 판단할 수 없으므로 같은 seed의 표현 간 차이를 함께 비교하였다.

| Representation | MAE mean | MAE SD | WAPE mean (%) | R² mean |
| --- | --- | --- | --- | --- |
| binary | 29.770 | 2.429 | 10.743 | 0.9489 |
| none | 30.262 | 2.679 | 10.921 | 0.9457 |
| raw_numeric | 30.622 | 2.599 | 11.050 | 0.9455 |
| raw_plus_binary | 30.175 | 2.385 | 10.889 | 0.9468 |

Table 7. TabNet test performance on daily pickup demand; means and MAE standard deviations across 15 seeds.

Table 8의 ΔMAE는 Comparison 열에서 앞에 쓴 표현의 MAE에서 뒤에 쓴 표현의 MAE를 뺀 값이다. Negative rate는 앞 표현의 MAE가 더 낮은 seed의 비율이다. 따라서 binary−raw와 binary−none의 음수는 binary에 유리하지만, raw plus binary−binary의 음수는 두 표현의 결합에 유리하다.

| Comparison | Mean ΔMAE | Median ΔMAE | Negative rate |
| --- | --- | --- | --- |
| binary − raw | -0.852 | -0.592 | 60.0% |
| binary − none | -0.492 | +0.184 | 46.7% |
| raw + binary − binary | +0.406 | -0.326 | 53.3% |

Table 8. Paired seed-level TabNet comparisons on daily pickup demand; negative rates refer to the first representation in each comparison.

Binary의 MAE는 raw보다 평균 0.852 낮았고 15개 seed 중 9개(60.0%)에서 raw보다 낮았다. None보다 낮은 MAE를 보인 경우는 7개(46.7%)였다. 각 seed에서 MAE가 가장 낮은 표현은 none과 raw plus binary가 각각 5회, binary가 3회, raw가 2회였다. 따라서 평균 성능은 binary에 유리하지만 모든 초기화에서 안정적인 우위를 보였다고 해석하기는 어렵다.

Fig. 5는 raw plus binary 조건의 TabNet 내재적 특성 중요도를 그룹별로 합산한 뒤 15개 seed에 걸쳐 평균한 결과이다. Binary weather의 평균 중요도는 0.0187로 raw numeric weather의 0.0109보다 높았으나, 지역 식별 정보 0.4924와 수요 이력 0.4379보다 작았다. 이는 해당 모델에서 날씨 표현이 활용되는 정도를 보여주는 보조 지표이며, binary의 독립적인 추가 정보나 성능 향상을 증명하지는 않는다. 성능의 seed 변동과 중요도의 seed 변동도 구분하여 해석한다.



Fig. 5. TabNet group-level feature importance for daily pickup demand under raw plus binary; mean ± SD across 15 seeds.

5. Discussion

5.1 Weather Representation Effects across Prediction Tasks

기본 표현 비교에서 집하의 일 단위 binary는 HGB와 XGBoost 모두 raw보다 낮은 MAE를 보였다. 그러나 none보다 우수했던 모델은 XGBoost뿐이었다. 배송의 일 단위와 짧은 시간 단위에서도 개선 여부는 모델과 비교 기준에 따라 달라졌다. 이는 원시 날씨 표현보다 유리한 변환을 찾는 것과 날씨 정보를 추가하는 것의 효용을 구분해야 함을 보여준다. Hess et al.도 음식 배달 자료에서 여러 날씨 특성을 검토했으나 외부 정보를 추가한 정확도 개선을 확인하지 못하였다 [2]. 서로 다른 데이터와 모델에서 나온 결과를 직접적인 성능 비교로 볼 수는 없지만, 날씨 정보의 가치가 조건부라는 해석은 본 연구와 연결된다. 임계값 분석에서도 집하의 일 단위에서 관찰된 방향은 후보 grid 전반에서 대체로 유지되었으나, 배송에서는 모델별 차이가 나타났다. 이는 특정 임계값 하나에 대한 의존을 점검한 결과이며 다른 시기·도시로의 일반화 검증과는 구분된다.

그룹 순열 중요도에서는 모든 일 단위 트리 모델의 예측이 수요 이력에 크게 의존하였다. Binary weather의 양의 중요도는 집하 XGBoost에서 확인되었으며 다른 조건에서는 일관되지 않았다. TabNet은 binary weather에 raw weather보다 높은 평균 중요도를 부여했지만 중요도 대부분은 수요 이력과 지역 식별 정보에 집중되었다. 두 방법은 산출 원리가 달라 중요도 수치를 직접 비교할 수 없다. 비교 가능한 범위는 이 분석들에서 날씨 특성의 비중이 제한적이었다는 정성적 관찰이다. 자기상관과 시계열 간 척도 차이가 중요도에 영향을 준다는 선행연구 [29]를 고려하면, 중요도는 독립적인 예측 기여의 순위보다 해당 학습 모델의 입력 활용 양상으로 읽는 것이 적절하다.

5.2 Interpretation and Practical Implications

일 단위에서 binary 입력은 시간별 상태의 비율이므로, 본 연구의 비교는 원시 수치형 요약과 상태 빈도 요약의 비교이기도 하다. 하루 평균 기온이 같아도 고온 상태가 나타난 시간의 비율은 다를 수 있다. 따라서 집하의 일 단위에서 나타난 차이를 순수한 0/1 변환의 효과나 시간 단위와 날씨 상태가 잘 맞는다는 하나의 원인으로 설명할 수는 없다. Rabanser et al.의 대상 시계열 이산화 [30]와 Gorishniy et al.의 수치형 임베딩 [27]은 표현의 중요성을 뒷받침하지만 본 연구의 시간 집계 효과를 직접 입증하지는 않는다. 현재 결과는 실제 예보의 오차를 포함하지 않은 조건에서 얻었으므로, 운영 적용에 앞서 예측 발행 시점에 이용 가능한 기상 예보로 다시 평가해야 한다. 날씨 미사용 기준선과의 차이, 과소예측·과대예측의 비용, 실제 처리 용량과 서비스 수준에 대한 영향도 함께 검토할 필요가 있다.

5.3 Limitations and Future Research

본 연구는 관찰 자료를 이용한 예측 분석으로 날씨가 집하·배송량을 인과적으로 변화시켰다는 결론을 제시하지 않는다. 완료 이벤트 건수에는 고객 수요뿐 아니라 기사 공급과 처리 용량 등의 영향이 포함될 수 있다. 분석은 LaDe의 다섯 도시와 2020년 5–10월, 도시 수준 기상 결합, 지역별 집계에 한정되며 도시 내부의 세부 날씨 차이는 반영하지 못한다. 기상 입력은 대상 구간의 과거 자료로 실제 사전 예측의 이용 가능성과 다르고, 수집 당시 API가 선택한 개별 기상 모델·격자의 상세 메타데이터도 저장되어 있지 않다. 한 번의 시간순 분할과 여러 seed의 반복은 시기별 재현성을 대신하지 않는다. 구조 변화에 따른 학습 구간 선택 [26]과 여러 평가 기간을 사용한 검증 [25]은 후속 연구에서 검토할 과제이다. 임계값 분석은 사전에 정한 243개 조합에 한정되며 통계적 유의성이나 보편적인 최적 임계값을 뜻하지 않는다. 그룹 순열은 시간·지역 및 그룹 간 의존성을 보존하지 못하고, TabNet 분석은 집하의 일 단위에만 적용되어 모델 간 일반화 범위가 제한된다. Random Forest [12]는 계산 비용으로 전체 실험 행렬에 포함하지 않았다. 향후 실제 예보 이력과 기사 공급, 집하 요청, 지역별 처리 용량을 결합하고 다른 도시·계절·플랫폼에서 재현성을 평가할 필요가 있다.

6. Conclusion

본 연구는 LaDe의 집하와 배송 완료 건수를 대상으로 날씨 표현에 따른 예측 성능과 특성 활용 양상의 차이를 분석하였다. 원시 수치형 요약과 시간별 이진 지표에서 파생한 상태 표현을 날씨 미사용 및 두 표현의 결합과 비교하였다. 일 단위의 상태 표현은 하루의 0/1 값이 아니라 해당 날씨 상태가 나타난 시간의 비율이다. 집하의 일 단위에서는 binary가 raw보다 두 모델 평균 MAE를 0.82 낮췄고 임계값 후보 전반에서도 그 방향이 대체로 유지되었다. 그러나 none 대비 개선은 모델에 따라 달랐으며 배송과 짧은 시간 단위로 일관되게 일반화되지 않았다. 그룹 순열 중요도와 TabNet 분석에서도 날씨 특성의 활용은 수요 이력 및 지역 정보에 비해 제한적이었다. 따라서 날씨 상태의 요약 방식은 특정 예측 조건에서 검토할 가치가 있지만 모든 도시 물류 수요예측에 적용할 수 있는 일반적인 개선책으로 볼 수는 없다. 실제 운영에서의 유용성은 예측 발행 시점에 이용 가능한 기상 예보와 운영 비용을 반영한 추가 검증이 필요하다.

7. References

[1] Wu, L., Wen, H., Hu, H., Mao, X., Xia, Y., Shan, E., Zheng, J., Lou, J., Liang, Y., Yang, L., Zimmermann, R., Lin, Y., & Wan, H. (2024). LaDe: The First Comprehensive Last-mile Express Dataset from Industry. Proceedings of the 30th ACM SIGKDD Conference on Knowledge Discovery and Data Mining, 5991–6002. https://doi.org/10.1145/3637528.3671548

[2] Hess, A., Spinler, S., & Winkenbach, M. (2021). Real-time demand forecasting for an urban delivery platform. Transportation Research Part E: Logistics and Transportation Review, 145, 102147. https://doi.org/10.1016/j.tre.2020.102147

[3] Yu, X., Lan, A., & Mao, H. (2023). Short-Term Demand Prediction for On-Demand Food Delivery with Attention-Based Convolutional LSTM. Systems, 11(10), 485. https://doi.org/10.3390/systems11100485

[4] Steinker, S., Hoberg, K., & Thonemann, U. W. (2017). The Value of Weather Information for E-Commerce Operations. Production and Operations Management, 26(10), 1854-1874. https://doi.org/10.1111/poms.12721

[5] Verstraete, G., Aghezzaf, E.-H., & Desmet, B. (2019). A data-driven framework for predicting weather impact on high-volume low-margin retail products. Journal of Retailing and Consumer Services, 48, 169-177. https://doi.org/10.1016/j.jretconser.2019.02.019

[6] Zha, D., Bhat, Z. P., Lai, K.-H., Yang, F., Jiang, Z., Zhong, S., & Hu, X. (2025). Data-centric Artificial Intelligence: A Survey. ACM Computing Surveys, 57(5), Article 129. https://doi.org/10.1145/3711118

[7] Chan, H., & Wahab, M. I. M. (2024). A machine learning framework for predicting weather impact on retail sales. Supply Chain Analytics, 5, 100058. https://doi.org/10.1016/j.sca.2024.100058

[8] Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, 785-794. https://doi.org/10.1145/2939672.2939785

[9] Friedman, J. H. (2001). Greedy Function Approximation: A Gradient Boosting Machine. The Annals of Statistics, 29(5), 1189-1232. https://doi.org/10.1214/aos/1013203451

[10] Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, E. (2011). Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, 12, 2825-2830. https://jmlr.org/papers/v12/pedregosa11a.html

[11] Arik, S. O., & Pfister, T. (2021). TabNet: Attentive Interpretable Tabular Learning. Proceedings of the AAAI Conference on Artificial Intelligence, 35(8), 6679-6687. https://doi.org/10.1609/aaai.v35i8.16826

[12] Breiman, L. (2001). Random Forests. Machine Learning, 45, 5-32. https://doi.org/10.1023/A:1010933404324

[13] Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. International Journal of Forecasting, 22(4), 679-688. https://doi.org/10.1016/j.ijforecast.2006.03.001

[14] Shwartz-Ziv, R., & Armon, A. (2022). Tabular Data: Deep Learning is Not All You Need. Information Fusion, 81, 84–90. https://doi.org/10.1016/j.inffus.2021.11.011

[15] Crivellari, A., Beinat, E., Caetano, S., Seydoux, A., & Cardoso, T. (2022). Multi-target CNN-LSTM regressor for predicting urban distribution of short-term food delivery demand. Journal of Business Research, 144, 844–853. https://doi.org/10.1016/j.jbusres.2022.02.039

[16] Open-Meteo. (n.d.). Historical Weather API. Retrieved September 9, 2026, from https://open-meteo.com/en/docs/historical-weather-api

[17] Scikit-learn developers. (n.d.). HistGradientBoostingRegressor. Scikit-learn 1.8 documentation. Retrieved September 9, 2026, from https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html

[18] Yan, H., Tan, H., Wang, H., Zhang, D., & Yang, Y. (2024). Robust Route Planning under Uncertain Pickup Requests for Last-mile Delivery. In Proceedings of the ACM Web Conference 2024, 3022–3030. ACM. https://doi.org/10.1145/3589334.3645595

[19] Grinsztajn, L., Oyallon, E., & Varoquaux, G. (2022). Why do tree-based models still outperform deep learning on typical tabular data? Advances in Neural Information Processing Systems, 35. https://doi.org/10.52202/068431-0037

[20] Majeed, A., & Hwang, S. O. (2024). A Data-Centric AI Paradigm for Socio-Industrial and Global Challenges. Electronics, 13(11), 2156. https://doi.org/10.3390/electronics13112156

[21] Jin, W., Wang, H., Zha, D., Tan, Q., Ma, Y., Li, S., & Lee, S.-I. (2024). DCAI: Data-centric Artificial Intelligence. In Companion Proceedings of the ACM Web Conference 2024, 1482–1485. ACM. https://doi.org/10.1145/3589335.3641297

[22] Nathan, B. S., Aravinth, P. M., Reddy, B. V. S., Sastry, C. C., Salunkhe, S., & Cep, R. (2026). Primacy of feature engineering over architectural complexity for intermittent demand forecasting. Scientific Reports, 16, 4792. https://doi.org/10.1038/s41598-026-35197-y

[23] Wang, C., Baratchi, M., Bäck, T., Hoos, H. H., Limmer, S., & Olhofer, M. (2022). Towards Time-Series Feature Engineering in Automated Machine Learning for Multi-Step-Ahead Forecasting. Engineering Proceedings, 18(1), 17. https://doi.org/10.3390/engproc2022018017

[24] Soleimani, A., Amin, S. H., Baki, F., & Shah, B. (2026). Forecasting weekly sales using lag-based feature engineering and a bagged tree ensemble. Machine Learning with Applications, 24, 100922. https://doi.org/10.1016/j.mlwa.2026.100922

[25] Cerqueira, V., Torgo, L., & Mozetič, I. (2020). Evaluating time series forecasting models: An empirical study on performance estimation methods. Machine Learning, 109, 1997–2028. https://doi.org/10.1007/s10994-020-05910-7

[26] Hirano, K., & Wright, J. H. (2022). Analyzing cross-validation for forecasting with structural instability. Journal of Econometrics, 226(1), 139–154. https://doi.org/10.1016/j.jeconom.2020.10.009

[27] Gorishniy, Y., Rubachev, I., & Babenko, A. (2022). On Embeddings for Numerical Features in Tabular Deep Learning. In Advances in Neural Information Processing Systems, 35. https://papers.neurips.cc/paper_files/paper/2022/file/9e9f0ffc3d836836ca96cbf8fe14b105-Paper-Conference.pdf

[28] Koutsandreas, D., Spiliotis, E., Petropoulos, F., & Assimakopoulos, V. (2022). On the selection of forecasting accuracy measures. Journal of the Operational Research Society, 73(5), 937–954. https://doi.org/10.1080/01605682.2021.1892464

[29] Kuti-Kreszács, M., Diosan, L., & Bodó, Z. (2026). Towards Explainable Decision Support in Demand Forecasting: Global Feature Importance for Multi-Series Tree-Based Models. Acta Universitatis Sapientiae, Informatica, 18, Article 13. https://doi.org/10.1007/s44427-026-00022-x

[30] Rabanser, S., Januschowski, T., Flunkert, V., Salinas, D., & Gasthaus, J. (2020). The effectiveness of discretization in forecasting: An empirical study on neural time series models. arXiv preprint arXiv:2005.10111. https://doi.org/10.48550/arXiv.2005.10111

