# 레퍼런스 32편과 현재 원고의 적합성 검토

검토일: 2026-09-09. 번호는 사용자가 제공한 목록을 그대로 유지했다.

검토 기준 원고는 docs의 최신 수정 파일인 「전준혁_LADE_수정중(Conclusion까지수정완).docx」다. 서론부터 결론 및 기존 참고문헌을 확인했다. 원고는 수정하지 않았다. [원고 추출본](manuscript-extracted.txt)의 P 번호는 Word XML의 문단 순서이며, 페이지 번호가 아니다. [제공 목록](references-provided.txt)도 함께 보관했다.

**32편을 모두 전문 통독한 결과는 아니다.** 각 문헌의 출판사·저자·대학 공개 자료를 찾아 확인했고, 접근 가능한 본문에서는 인용하려는 주장과 관련된 절·부록·표를 읽었다. 접근 제한이 있는 문헌은 초록 또는 서지 확인으로 구분했다. 따라서 아래 결과는 전체 목록에 대한 적합성 심사와 서지 검증이며, 일부 문헌의 본문 검토는 미완료다. 원문을 확보하지 못했다는 이유로 논문이 존재하지 않거나 내용이 부적절하다고 단정하지 않았다.

## 1. 원고의 주장과 검토 기준

우리 연구의 중심은 LaDe의 수거·배송 완료 이벤트를 지역·시간 단위로 집계하고, no-weather / raw numeric / binary / raw-plus-binary를 같은 표본·분할·모델 조건에서 비교하는 것이다. 주된 결과는 pickup 일 단위에서 이진 표현의 상대적 이점이 관찰되지만, 다른 수요 유형·시간 단위·모델로 일반화되지 않는다는 점이다. 새 모델 제안, 날씨의 인과효과 추정, 실제 배차 비용 절감의 검증은 현재 연구의 범위가 아니다.

따라서 다음을 구별했다.

- 수요예측 문제 자체의 선행연구와 경로·배차 최적화의 운영 배경 문헌.
- 날씨 정보의 예측 가치와 날씨 표현 방식의 비교 근거.
- 입력 표현의 중요성을 뒷받침하는 연구와 이진화의 우월성을 직접 입증하는 연구.
- Related Work에 필요한 실증 연구와 실험 절에 배치할 알고리즘·소프트웨어·지표 출처.

## 2. 먼저 고쳐야 할 인용과 논리

### 2.1 기존 날씨 연구의 범위를 너무 좁게 설명하고 있다

현재 Related Work P014는 기존 연구가 대부분 날씨의 표현보다 포함 여부에 집중한다고 설명한다. 그러나 [2]의 **Appendix B, 출판본 p.17**에는 절대·상대기온, 풍속·습도, 주야간 boolean, 날씨 요약 지표(-1/0/+1), 시차 변수가 나온다. 외부 정보로 정확도가 개선되지 않았다는 결과도 보고한다. [7] 역시 time-shifted weather features를 다룬다. 기존 연구에 날씨 특성 설계가 없었다는 방향으로 쓰면 안 된다. [Hess 본문](https://code.webartifex.biz/alexander/urban-meal-delivery-demand-forecasting/raw/branch/main/paper_published_in_tre.pdf), [Chan–Wahab 초록](https://www.sciencedirect.com/science/article/pii/S2949863524000013).

차별점은 **LaDe의 수거·배송과 시간 단위별로 네 가지 날씨 표현을 통제 비교하고 임계값 민감도와 중요도를 함께 평가한 실험 설계**로 좁히는 것이 적절하다. 이번 32편의 확인만으로 선행연구 전체에 같은 비교가 없다고 증명한 것은 아니다.

### 2.2 수요를 둘로 나누었다는 사실만으로 독창성을 주장하기 어렵다

[3]은 이미 food delivery의 send-out demand와 received demand를 분리한다. 우리 연구의 LaDe-P/LaDe-D는 발송인의 택배 수거와 수취인의 배송이라는 별도 운영 과정이므로, 음식배달의 발신·수신 수요와 같은 개념으로 쓰면 안 된다. 분리 자체보다 각 과정에서 날씨 표현의 효과를 비교했다는 점이 중요하다. [Yu–Lan–Mao, Introduction 및 §3.1](https://www.mdpi.com/2079-8954/11/10/485), [LaDe §3](https://arxiv.org/pdf/2306.10675).

### 2.3 현재 본문의 명백한 인용 오류

- P006의 수치형 날씨 변수 설명에 붙은 **[4–6] 중 [6]은 DCAI survey**다. 구체적인 날씨 변수 사용 사례의 직접 출처로 부적합하다. 또한 “해당 내용을 ... 추가로 인용해야 한다”는 편집 메모가 본문에 남아 있다.
- P087의 **MASE 출처 [12]는 [13]으로 수정**해야 한다. [12]는 Random Forests다.
- P016의 **HGB 구현·효율 설명을 2011년 scikit-learn 논문 [10]만으로 뒷받침할 수 없다.** [10]은 라이브러리 인용으로 유지하고 HGB 공식 문서와 사용 버전을 함께 명시한다. HGB는 공식 문서상 0.21에서 추가됐다. [공식 문서](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html).
- [8], [9]는 부스팅 알고리즘의 출처다. “tabular forecasting에서 강한 기준선”이라는 광범위한 성능 주장은 비교 실험 문헌 [14] 등을 통해 범위를 한정해야 한다.

### 2.4 인용을 붙이기 전에 해석 범위를 점검할 부분

- 원고 §3.1은 AOI를 집계에서 제외했다고 하지만 P013·P061은 AOI를 실제 설계·입력에 포함한 듯 설명한다. Related Work와 방법 절의 공간 단위 설명을 맞춰야 한다.
- 30분·1시간·1일이 **집계 간격인지 실제 예측 발행 시점으로부터의 lead time인지** 구분해야 한다. 원고 P024는 해당 구간의 수요를 목표값으로 설명한다. 다단계 예측 문헌 [25], [27]을 이 세 집계 간격과 바로 동일시할 수 없다.
- 수거·배송 완료 건수는 소비자 주문 발생 수요와 다르다. 주문·배차·처리량의 영향을 함께 반영할 수 있으므로 음식 주문량·소매 판매량 문헌의 결론을 그대로 이식할 수 없다.
- 관측 날씨와 실제 예보 날씨의 구분 및 예측 시점의 가용성을 명시해야 한다. 시간순 데이터 분할만으로 목표 구간의 날씨 정보가 사전 이용 가능했음을 보장하지는 않는다. 이는 원고에서 추가 확인이 필요한 사항이며, 이번 검토에서 코드상의 누수를 확정한 것은 아니다.
- raw-plus-binary에서 binary는 raw의 변환이므로 두 그룹에 정보 중복이 있다. 한 그룹의 낮은 순열 중요도가 날씨 전체의 무용성을 뜻하지 않는다. 그룹 간 의존성과 비현실적 조합 발생을 고려하는 [31]이 이 해석에 유용하다.
- 같은 평가 표본에서 WAPE = Σ|오차| / Σ실제수요이고 MAE = Σ|오차| / n이므로 두 지표의 모델 순위는 같다. MAE와 WAPE를 함께 제시하는 장점은 규모와 상대오차의 해석이며, 독립적인 두 성능 검증으로 설명하지 않는다.

## 3. 문헌별 검토

확인 범위에서 **본문**은 관련 절을 직접 확인했다는 뜻이며 전문 통독을 뜻하지 않는다. **초록**은 세부 방법·표의 검증이 남아 있다는 뜻이다. **서지**는 적합성의 최종 판단을 보류한다.

### [1] Wu et al. — LaDe

**판정: 필수 유지. 확인 범위: 공개 프리프린트 본문, 출판 서지 대조.**

LaDe-P/LaDe-D의 운영 과정, 데이터 필드, 도시별 특성 및 벤치마크가 우리 연구의 데이터 출처와 직접 연결된다. 공개 본문 §3과 Fig.1이 수거·배송 구분의 근거다. 날씨 표현의 우위나 우리 집계·분할·실험 수치의 출처는 아니다. 서론과 §3.1에 배치한다.

제공한 KDD 2024 제목의 **Express**는 유지한다. 공개 arXiv판은 제목에 **Delivery**를 사용하므로 버전을 혼합하지 않는다. KDD 출판 페이지는 5991–6002로 보완할 수 있다. [공개 본문](https://arxiv.org/pdf/2306.10675), [KDD 서지 대조](https://dblp.org/rec/conf/kdd/WuWHMXSZLLYZLW24).

### [2] Hess, Spinler & Winkenbach — Real-time demand forecasting

**판정: 핵심 유지, 현재 요약 보강. 확인 범위: 출판본 본문·부록.**

격자별 단기 음식배달 수요, 간헐성과 이중 계절성, 수요 이력 길이에 따른 모델 성능을 다룬다. 날씨 효과의 조건부 성격에도 직접 연결된다. Appendix B는 여러 날씨 표현을 시도했으나 외부 정보가 정확도를 개선하지 못했다고 보고한다. 따라서 “날씨를 넣으면 개선된다” 또는 “선행연구는 원시 수치만 썼다”의 근거로 사용하면 안 된다.

Related Work의 도시 수요예측과 날씨 효과 단락을 잇는 핵심 문헌이다. 서지정보는 제공 목록과 부합한다. [출판본, §1·§4·Appendix B](https://code.webartifex.biz/alexander/urban-meal-delivery-demand-forecasting/raw/branch/main/paper_published_in_tre.pdf).

### [3] Yu et al. — Attention-Based ConvLSTM

**판정: 핵심 유지, 저자 수정. 확인 범위: 출판사에 색인된 본문 발췌, §1·§3.1·§3.2.**

Shenzhen 음식배달의 시공간 수요를 attention과 ConvLSTM으로 예측한다. 발신 수요와 수신 수요를 별도로 정의하므로 우리 연구의 대상별 분석과 연결하기 좋다. 그러나 두 수요를 LaDe의 택배 수거·배송과 동일하다고 서술할 수 없고, 날씨의 원시 수치형 대 이진형 비교 실험으로 인용할 근거도 확인하지 못했다.

**정확한 저자: Yu, X., Lan, A., & Mao, H.** 제공한 Peng, Zhu, Liu는 해당 논문의 저자 목록과 다르다. 제목·연도·권호·논문번호·DOI는 부합한다. [출판사 본문과 저자](https://www.mdpi.com/2079-8954/11/10/485).

### [4] Steinker, Hoberg & Thonemann — Weather information for e-commerce

**판정: 날씨의 운영 가치에 핵심, 세부 방법 판단은 잠정. 확인 범위: 출판사 초록.**

유럽 온라인 패션 소매업체의 일별 판매 예측에 일조·기온·비를 활용하고, 예측 정확도 개선과 주문처리센터 인력 계획을 연결한다. 날씨의 예측 가치와 운영상 의미를 설명하는 데 적합하다. 우리 연구에서 실제 인력 비용 절감이 입증됐다는 근거가 되지는 않는다.

서지정보는 부합한다. 유료 본문에 접근하지 못했으므로 정확한 변수 변환·비선형항·극단 날씨 처리 방식은 검토 미완료다. “이 연구는 raw 변수만 사용했다”는 문장은 보류한다. [출판사 초록](https://journals.sagepub.com/doi/abs/10.1111/poms.12721).

### [5] Verstraete, Aghezzaf & Desmet — Weather impact on retail products

**판정: 유지 가능, 세부 방법 판단은 잠정. 확인 범위: 대학 저장소 초록·출판 서지.**

날씨 의존 상품의 짧은 예보 가용 기간과 긴 조달 리드타임 사이 문제를 다룬다. 단기는 회귀 모델 선택, 장기는 과거 날씨를 이용한 판매 시뮬레이션·분포 구성으로 접근한다. 날씨 가치의 시간 범위와 불확실성을 논의하는 데 적합하다.

단순한 날씨 포함/제외 연구로 축소하면 안 된다. 우리 이진화 비교 또는 임계값의 근거는 아니다. 서지는 부합한다. 저장소 PDF가 **UGent only**로 제한돼 본문 미확보다. [대학 저장소](https://biblio.ugent.be/publication/8604299), [출판사](https://www.sciencedirect.com/science/article/pii/S0969698918307203).

### [6] Zha et al. — Data-centric AI survey

**판정: 개념적 배경으로 유지. 확인 범위: 공개 프리프린트 본문, Data Preparation의 feature extraction/transformation 부분.**

모델 개발과 함께 데이터 준비·특성 변환 등을 체계적으로 개선한다는 관점의 근거다. 우리처럼 모델을 고정하고 입력 표현을 비교하는 설계의 동기를 설명할 수 있다. 하지만 날씨 변수 다섯 가지의 사용 관행이나 특정 이진 임계값의 성능을 입증하지 않는다.

Related Work에서 입력 표현의 중요성을 소개할 때 간결하게 사용한다. 제공한 2025 ACM DOI와 공개 프리프린트의 연도를 구분한다. 세부 출판 권호는 최종 ACM 인용 내보내기로 보완하는 것이 좋다. [공개 본문, p.13](https://arxiv.org/pdf/2303.10158), [출판 DOI](https://doi.org/10.1145/3711118).

### [7] Chan & Wahab — Weather impact on retail sales

**판정: 날씨 특성 설계의 핵심 후보. 확인 범위: 출판사 초록, 본문 미확보.**

캐나다 소매 자료에서 시간 이동 날씨 특성, 예측 성능, 특성별 중요도·영향을 다룬다. 날씨의 활용 여부뿐 아니라 시간 정렬·특성 구성까지 고려한다는 점이 중요하다. 현재 원고 P014의 time-shifted features 설명은 부합하지만 뒤의 “포함 여부에 초점”이라는 일반화는 좁혀야 한다.

서지정보는 부합한다. 정확한 shift 정의, 예보의 사용 여부, 수치형/범주형 처리, 평가 분할은 초록만으로 확정하지 않는다. [출판사 초록](https://www.sciencedirect.com/science/article/pii/S2949863524000013).

### [8] Chen & Guestrin — XGBoost

**판정: 방법 절에 필수 유지. 확인 범위: 공개 본문, 알고리즘 기여·§3.4·결론.**

정규화 트리 부스팅, 희소성 처리, 확장 가능한 학습 구현의 출처다. XGBoost 선택과 구현 설명에 적합하다. 모든 도시 수요예측에서 딥러닝보다 우수하다거나 이진 날씨가 항상 유리하다는 근거는 아니다.

서지는 부합한다. Related Work의 주제 전개를 길게 차지하기보다 §3.3에 인용한다. [논문 본문](https://arxiv.org/pdf/1603.02754).

### [9] Friedman — Gradient Boosting Machine

**판정: 방법론 출처로 유지 가능. 확인 범위: 출판사 서지·검색에 표시된 초록 일부. 본문 확보 실패.**

Gradient boosting의 원리 설명에 해당하는 문헌이다. 주제상 날씨 표현 또는 물류 수요예측의 실증 근거로 배치할 이유는 없다. HGB의 현대적 histogram 구현을 직접 소개한 논문으로도 쓰지 않는다.

제공한 연도·권호·페이지·DOI는 확인한 출판 서지와 부합한다. 출판사·대학 PDF 경로들을 시도했으나 읽을 수 있는 본문을 확보하지 못했으므로 세부 수식 대조는 남아 있다. [출판 DOI](https://doi.org/10.1214/aos/1013203451).

### [10] Pedregosa et al. — Scikit-learn

**판정: 소프트웨어 출처로 유지, HGB 직접 근거로는 부족. 확인 범위: JMLR 본문과 HGB 공식 문서.**

scikit-learn의 설계·API·성능·생태계를 소개하는 라이브러리 논문이다. 사용 소프트웨어 출처에 적합하다. 2011년 논문에 이후 추가된 HistGradientBoostingRegressor의 구현 특성을 귀속하면 안 된다.

서지는 부합한다. §3.3에 [10]과 실제 사용 버전을 기재하고 HGB 설명은 공식 문서를 보완한다. [JMLR 본문](https://jmlr.org/papers/volume12/pedregosa11a/pedregosa11a.pdf), [HGB 문서](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html).

### [11] Arık & Pfister — TabNet

**판정: 방법·해석 절에 유지. 확인 범위: 공개 본문, 설계와 Interpretability 부분.**

순차적 attention으로 표본별 특성을 선택하고 local/global 중요도를 제시하는 구조다. 우리 TabNet 보조 실험과 마스크 기반 중요도 설명에 맞는다. TabNet 중요도와 순열 중요도가 같은 양을 측정한다고 쓰거나, 중요도만으로 인과효과를 주장하면 안 된다.

서지는 부합한다. 원고의 15-seed 결과·이진 우위·불안정성은 우리 실험의 결과이지 이 문헌의 결과가 아니다. [공개 본문](https://arxiv.org/pdf/1908.07442), [AAAI 출판 DOI](https://doi.org/10.1609/aaai.v35i8.16826).

### [12] Breiman — Random Forests

**판정: 사용 목적을 정해 유지. 확인 범위: 저자 공개 본문, §10·§11.**

Random Forest 설명 외에도 변수 교란에 따른 오차 증가와 의존 변수의 해석 문제를 다룬다. 따라서 RF가 본 실험에서 제외됐다고 반드시 삭제할 문헌은 아니다. 순열 중요도의 역사적 배경에 사용할 수 있다. 다만 원 논문의 OOB 기반 중요도와 우리 validation MAE 기반 그룹 순열을 구분한다.

서지는 부합한다. 현재 MASE 문장의 [12] 인용은 잘못됐으며 [13]으로 바꿔야 한다. [저자 공개 본문](https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf).

### [13] Hyndman & Koehler — Forecast accuracy

**판정: 평가 지표 절에 필수 유지. 확인 범위: 저자 공개 원고, §2·MASE 관련 설명.**

규모 의존 지표와 백분율 지표의 문제, 0 또는 작은 수요값에서의 문제, 시계열 간 비교를 위한 scaled error를 설명한다. 우리 MAE·MASE 사용과 희소 수요 평가의 주의점을 연결하기에 적합하다.

제공 서지는 부합한다. WAPE를 언제나 최선의 지표라고 보증하는 문헌으로 확대하지 않는다. 현재 §3.3의 MASE 인용번호를 이 문헌으로 수정한다. [저자 공개 원고](https://robjhyndman.com/papers/mase.pdf), [저자 출판 목록](https://robjhyndman.com/publications/another-look-at-measures-of-forecast-accuracy/).

### [14] Shwartz-Ziv & Armon — Tabular data

**판정: 추가 권장, 페이지 수정. 확인 범위: 공개 본문, 성능표·실험 해석.**

여러 tabular 데이터에서 XGBoost와 딥러닝 모델 및 앙상블을 비교한다. 트리 모델을 기준선으로 두는 이유를 [8], [9]보다 직접적으로 뒷받침한다. 다만 XGBoost의 보편적 우월성을 주장하지 않으며 딥러닝과 XGBoost 앙상블의 장점도 함께 보고한다.

**페이지는 84–96이 아니라 84–90.** 나머지 제공 DOI·권·연도는 부합한다. Related Work에서 한 문장, 방법 절에서 모델 선택 근거로 적합하다. [공개 본문, Table 2 및 후속 논의](https://arxiv.org/pdf/2106.03253), [출판사 서지](https://www.sciencedirect.com/science/article/pii/S1566253521002360).

### [15] Crivellari et al. — Multi-target CNN-LSTM

**판정: 직접 관련 선행연구로 추가 권장, 서지 수정. 확인 범위: 출판사·대학 초록.**

지역별 시계열을 이용해 하나의 CNN-LSTM 모델로 여러 서비스 지역의 단기 음식배달 수요를 예측한다. 도시 수요의 공간 분포·시간 변화·라이더 배분 동기를 설명하기 좋다. 날씨 이진화 효과의 근거로 사용할 수는 없다. 날씨 입력 여부 등의 세부 구성은 본문 미확보로 보류한다.

**정정: Journal of Business Research, 144, 844–853; DOI 10.1016/j.jbusres.2022.02.039.** 제공된 145, 332–343, .050은 해당 제목과 일치하지 않는다. 출판사 저자는 Thiago Cardoso로 표시되므로 추가 이니셜 N.도 원문 기준 재확인한다. [출판사](https://www.sciencedirect.com/science/article/pii/S014829632200159X), [대학 기록](https://scholars.lib.ntu.edu.tw/entities/publication/0746e41a-4c46-4945-b638-815e290134bf).

### [16] Narkhede et al. — AI-driven urban food demand

**판정: 보류. 확인 범위: 저자 개인 페이지의 연구 소개.**

저자 페이지에 유사 제목과 IEEE InGARSS 2025, 거래 이력 및 위성 유래 날씨를 이용한 연구 소개가 있다. 따라서 “존재하지 않는 논문”이라고 판단할 수는 없다. 그러나 제공된 전체 제목·공저자·개별 논문 DOI·실험 방법을 출판 원문으로 확인하지 못했다.

제공 DOI는 개별 논문을 확정할 수 있는 형태로 확인되지 않았다. 날씨와 도시 음식 수요라는 주제 적합성은 높아 보이지만, 제목만 보고 결과·특성 표현을 추정해 인용하지 않는다. IEEE 논문 페이지 또는 PDF 확보 후 판단한다. [저자 연구 소개](https://praanav.in/).

### [17] Kodikara et al. — Ensemble algorithms for route optimization

**판정: 보류, 운영 배경 후보. 확인 범위: 저자 ORCID 서지와 학회 목차.**

제목상 날씨·휴일을 고려한 last-mile 경로 최적화와 관련된다. 하지만 본문이 없어 정확한 예측 목표가 수요·이동시간·다른 경로 지표 중 무엇인지 확정하지 않는다. 이를 수요예측의 직접 실증 근거로 분류하지 않는다.

**학회는 SCSE가 아니라 2022 6th SLAAI International Conference on Artificial Intelligence.** 저자 ORCID의 DOI는 **10.1109/SLAAI-ICAI56923.2022.10002604**다. 제목에는 출판 메타데이터상 Deilivery 오탈자 변형도 있어 최종 IEEE 인용정보와 통일한다. [저자 ORCID](https://orcid.org/0000-0002-3317-4811), [학회 목차](https://www.proceedings.com/content/067/067114webtoc.pdf).

### [18] Yan et al. — Robust route planning

**판정: 서론 운영 배경으로 선택 사용. 확인 범위: 공개 투고본의 초록·서론 발췌와 출판 서지 대조.**

사전 예정 배송과 확률적으로 발생하는 수거 요청을 함께 다루며, conformal prediction과 강화학습을 연결한 경로 계획을 제안한다. pickup과 delivery가 서로 다른 운영 제약을 가진다는 설명에 유용하다. 날씨 표현 비교나 수요 MAE 개선의 직접 근거는 아니다.

제공 DOI는 제목과 부합하고 페이지는 3022–3030이다. 열람한 공개본은 익명 투고본이므로 그 안의 임시 연도·학회 표기를 출판 서지로 복사하면 안 된다. [공개 투고본](https://openreview.net/pdf?id=Kq3qDfgxPa), [출판 서지 대조](https://dblp1.uni-trier.de/rec/conf/www/YanTWZY24.html).

### [19] Ranathunga et al. — Integrated first-mile/last-mile simulation

**판정: 현 Related Work에서는 제외 우선, 본문 판단은 보류. 확인 범위: 학회 목차·서지.**

제목이 가리키는 통합 수거·배송 네트워크 효율 평가와 우리 날씨 표현 실험 사이의 연결은 간접적이다. 원문을 확보하지 못했으므로 시뮬레이션 구성·수치 결과는 검증하지 않았다. 포함하려면 서론에서 통합 운영의 배경으로 목적을 명확히 해야 한다.

**학회는 IEEM이 아니라 SCSE 2022, 페이지 246–253**으로 학회 목차와 대조된다. DOI 후보 **10.1109/SCSE56529.2022.9905083**는 추가 서지에서 찾았으나 IEEE 상세 본문은 접근 제한으로 확인하지 못했다. 제공한 IEEM DOI를 그대로 사용하면 안 된다. [학회 목차](https://www.proceedings.com/content/065/065781webtoc.pdf), [확인 대상 IEEE 페이지](https://ieeexplore.ieee.org/document/9905083).

### [20] Yıldız & Kalayci — GBDT medical diagnosis

**판정: 제외 권장. 확인 범위: arXiv 초록·본문 일부.**

의료 tabular 분류에서 GBDT와 전통 ML·딥러닝 모델을 비교하는 연구다. 우리 시계열 수요 회귀·날씨 표현의 직접 선행연구가 아니다. 트리 모델 기준선의 타당성은 범용 비교 문헌 [14]로 설명할 수 있어 이 문헌을 더하면 논점이 분산된다.

arXiv 번호와 제목은 부합한다. 첫 저자의 전체 표기는 A. Yarkın Yıldız이므로 이니셜을 작성할 때 확인한다. 2024 프리프린트로 인용하는 것은 가능하되 이후 출판본과 섞지 않는다. [arXiv 본문](https://arxiv.org/html/2410.03705v1).

### [21] Hoque et al. — Electricity stacked ensemble

**판정: 보류, 우선순위 낮음. 확인 범위: 외부 서지에서 후보 식별, IEEE 본문 미확보.**

전력 수요와 feature engineering이라는 제목상 접점은 있으나, 원문을 직접 읽지 못했으므로 방법·결과의 적합성을 확정하지 않는다. 현재 원고는 stacking을 수행하지 않아 이를 길게 소개할 이유도 약하다.

제공 DOI를 그대로 사용할 수 없다. 복수 서지에서 발견한 후보는 **10.1109/WIECON-ECE69386.2025.11526270**, pp.533–538이다. 이는 최종 확정 교정값이 아니라 IEEE 출판정보 확인 대기 값이다. [확인 대상 IEEE 페이지](https://ieeexplore.ieee.org/document/11526270).

### [22] Majeed & Hwang — DCAI paradigm

**판정: 선택 사용, [6]과 중복. 확인 범위: 출판사에 색인된 본문 §2.2·§10 발췌.**

Model-centric/data-centric 접근의 문제·개념·기술·응용을 종합하는 논의다. 입력 데이터 설계에 주목하는 넓은 배경으로는 적합하지만 물류 날씨 이진화의 실증 근거는 아니다. [6]을 유지한다면 Related Work에서 두 개의 일반론을 길게 반복할 필요는 없다.

제공 제목·DOI는 부합한다. 사용하더라도 개념적 배경 한 문장 정도가 적절하다. [출판사 본문](https://www.mdpi.com/2079-9292/13/11/2156).

### [23] Jin et al. — DCAI

**판정: 제외 권장, 문헌 성격과 저자 수정. 확인 범위: 저자 소속 대학 초록·출판 서지.**

이 문헌은 WWW’24의 **DCAI 워크숍 소개/제안 성격의 4쪽 문서**다. 새로운 feature engineering 기법의 성능 검증 논문처럼 서술하면 안 된다. 일반적 개념 근거는 [6]이 더 충분하다.

제공 목록에서 **Sharon Li와 Su-In Lee가 누락**됐다. 전체 저자는 Wei Jin, Haohan Wang, Daochen Zha, Qiaoyu Tan, Yao Ma, Sharon Li, Su-In Lee이며 페이지는 1482–1485다. DOI는 부합한다. [소속 대학 초록·서지](https://experts.illinois.edu/en/publications/dcai-data-centric-artificial-intelligence/).

### [24] Nathan et al. — Primacy of feature engineering

**판정: 조건부 추가 권장, 과도한 제목 일반화 금지. 확인 범위: 출판본 PDF, Component analysis와 Tables 4–5.**

자동차 부품의 월별 간헐 수요에서 발생확률·조건부 수요량을 평활한 SHOS 특성을 제안한다. 동일 모델의 특성 추가 효과를 비교한다는 설계는 우리 연구와 잘 연결된다. 그러나 날씨 변환이 아니며, “feature engineering은 언제나 모델 복잡도보다 중요하다”는 보편 명제를 제공하지 않는다.

Table 4는 SHOS 추가의 이점을 보여주지만 Table 5의 MAE는 Hurdle_SHOS 0.0701, +SHOS 0.0712로 hurdle 쪽이 조금 낮다. 제목·요약을 근거로 단일 단계가 모든 지표에서 우수하다고 쓰지 않는다. **논문번호는 1640이 아니라 4792**, 공저자 **Robert Cep 추가**가 필요하다. [출판본 PDF, p.13](https://www.nature.com/articles/s41598-026-35197-y.pdf).

### [25] Wang et al. — Time-series feature engineering in AutoML

**판정: 입력 특성 설계 배경에 추가 가능, 서지 전면 수정. 확인 범위: 출판사 본문, §1–3 및 실험 개요.**

auto-sklearn과 tsfresh를 결합하고 이력 window 크기와 특성 추출을 최적화해 다단계 예측을 평가한다. 모델 구조만이 아니라 데이터 표현·이력 길이가 중요하다는 배경에 적합하다. 고정 임계값 날씨 이진화의 직접 선행연구는 아니다.

**정정: Engineering Proceedings, 18(1), 17; DOI 10.3390/engproc2022018017.** ITISE 2022 발표 논문이며 ACM SAC가 아니다. **Markus Olhofer가 제공 저자 목록에서 누락**됐다. [출판사 본문·서지](https://www.mdpi.com/2673-4591/18/1/17), [저자 기관 공개본](https://www.honda-ri.de/pubs/pdf/5120.pdf).

### [26] Soleimani et al. — Weekly sales forecasting

**판정: 선택 사용, 서지 수정. 확인 범위: 출판사 초록·highlights.**

Walmart의 주별 store-department 판매에 시차·이동통계 등과 bagging/stacking을 결합하는 연구다. 시간순 평가와 수요 이력 특성의 활용 사례로 연결할 수 있다. 하지만 우리 연구는 stacking을 제안하지 않고 날씨 표현을 통제 비교하므로 핵심 문헌까지는 아니다.

**정정: Machine Learning with Applications, 24, 100922; DOI 10.1016/j.mlwa.2026.100922.** 제공한 19, 100278, .100278은 제목과 일치하지 않는다. 본문 전체를 확인하지 못해 leak-safe라는 저자 표현을 실제 누수 없음으로 검증한 것은 아니다. [출판사 초록·서지](https://www.sciencedirect.com/science/article/pii/S2666827026000873).

### [27] Sulandari et al. — Time-series cross validation

**판정: 방법·한계 절에 선택 사용, 서지 수정. 확인 범위: 출판본 PDF, 서론·평가 설계.**

말레이시아 시간별 전력 자료를 24개 일별 시계열로 분리하고 rolling-window 평가로 1–7-step 오차를 비교한다. 평가 시간 순서와 horizon별 성능 차이를 설명할 수 있다. 우리 70/15/15 단일 시간순 분할을 rolling CV라고 부르는 근거로 사용할 수는 없다.

**PDF에 명시된 DOI는 10.18502/kls.v8i1.15584이며 페이지는 229–238.** 제공한 v9i1과 330–343은 수정한다. [출판본 PDF](https://knepublishing.com/index.php/KnE-Life/article/download/15584/24950).

### [28] Hirano & Wright — Cross-validation under instability

**판정: 한계·향후 평가에 선택 사용, 서지 수정. 확인 범위: 출판사에 공개된 서론·분석·결론 발췌, 저자 출판 목록.**

구조적 불안정성 아래에서 예측에 사용할 추정 window를 선택하는 문제를 다루며, quasi-Bayesian/Laplace 방식도 검토한다. 시간 변화에 따른 평가와 학습 기간 선택의 배경으로 적합하다. 일반적인 “시간순 분할은 항상 올바르다” 또는 “70/15/15가 최적이다”의 근거는 아니다.

**정정: 2022, Journal of Econometrics, 226(1), 139–154; DOI 10.1016/j.jeconom.2020.10.009.** 제공한 연도·권호·페이지·DOI가 모두 다르다. [출판사](https://www.sciencedirect.com/science/article/pii/S0304407620304024), [저자 출판 목록](https://keihirano.github.io/research.html).

### [29] Gorishniy, Rubachev & Babenko — Numerical embeddings

**판정: 새 후보 중 우선 추가 권장. 확인 범위: NeurIPS 본문, §2–3.**

같은 수치형 입력을 piecewise-linear encoding 또는 periodic embedding으로 표현하면 여러 tabular 신경망의 성능이 달라짐을 분석한다. “수치형 정보의 표현 방식 자체가 학습에 중요하다”는 주장과 직접 연결된다.

다만 이 논문의 piecewise-linear 표현은 원시 수치 정보를 보존하도록 설계돼 우리 임계값 이진화와 다르다. 따라서 이진화가 우수하다는 직접 근거로 사용하지 않는다. 저자·연도·arXiv 번호는 부합한다. NeurIPS 논문으로 인용한다면 공식 proceedings 링크를 쓰고 arXiv DOI와 버전을 구분한다. [NeurIPS 본문](https://papers.neurips.cc/paper_files/paper/2022/file/9e9f0ffc3d836836ca96cbf8fe14b105-Paper-Conference.pdf), [공식 서지](https://papers.nips.cc/paper_files/paper/2022/hash/9e9f0ffc3d836836ca96cbf8fe14b105-Abstract-Conference.html).

### [30] Koutsandreas et al. — Accuracy measure selection

**판정: 평가 지표 절에 추가 가능, 서지 수정. 확인 범위: 저자 accepted manuscript의 초록·서론 및 대학 서지.**

지표 선택과 학습 손실·평가 지표의 일치 여부가 모델 순위에 미치는 영향을 비교한다. 평가 목적에 맞는 지표 선택을 설명하기에 적합하다. 특히 같은 범주의 지표들 사이 순위 차이가 작다는 결과가 있어, “지표를 바꾸면 순위가 반드시 크게 변한다”는 주장으로 인용하면 안 된다.

**정정: Journal of the Operational Research Society, 73(5), 937–954.** DOI는 제공값과 부합한다. 우리 WAPE의 개별 계산식이나 운영적 최적성을 이 논문이 자동으로 보증하지는 않는다. [대학 서지](https://researchportal.bath.ac.uk/en/publications/on-the-selection-of-forecasting-accuracy-measures/), [accepted manuscript](https://purehost.bath.ac.uk/ws/files/218369274/JORS_2021_Error_measures_post_print_.pdf).

### [31] Kuti-Kreszács, Dioşan & Bodó — Global feature importance

**판정: 새 후보 중 우선 추가 권장. 확인 범위: 출판사 본문, §2.2·§2.4·§3·결과·결론.**

합성 다중 시계열에서 lag와 외생변수, 스케일, 상관, 분포 밖 입력이 트리 중요도·SHAP·그룹 순열 중요도에 미치는 영향을 비교한다. 우리 history/calendar/ID/weather 해석과 특히 잘 연결된다.

날씨는 합성 데이터의 외생변수 예시이므로 실제 도시 물류의 날씨 효과를 입증한 논문은 아니다. 그룹 중요도의 장점뿐 아니라 상관과 비현실적 순열 입력의 한계를 설명하는 데 사용한다. 서지는 **Acta Universitatis Sapientiae, Informatica, 18, 13 (2026)**으로 보완할 수 있다. [출판사 본문](https://link.springer.com/article/10.1007/s44427-026-00022-x).

### [32] Zewdu & Chen — Categorical encoding and shear strength

**판정: 핵심 Related Work에서는 제외 우선, 유사 실험 설계 사례로는 선택 가능. 확인 범위: 출판본 PDF, 문제 정의·모델·표현 비교.**

구조물 접합면의 monolithic/rough/smooth 조건을 one-hot·여러 label encoding·마찰계수로 표현해 모델 성능을 비교한다. 동일 대상의 표현 선택을 여러 모델에서 비교한다는 점은 닮았다. 그러나 원래 범주형 조건의 인코딩이며, 연속형 날씨를 임계값으로 이진화하는 문제와는 다르다.

[29]가 우리 수치형 표현 논의에 더 직접적이다. DOI는 부합한다. PDF의 첫 저자는 **Woubishet Zewdu Taffese**, 웹 메타데이터는 Woubishet Zewdu로 달라 최종 인용 시 성·이니셜을 확인한다. [출판본 PDF](https://www.dpi-proceedings.com/index.php/shm2025/article/viewFile/37535/36108), [출판사 메타데이터](https://dpi-proceedings.com/index.php/shm2025/article/view/37535).

## 4. 재작성 전 권장 배치

| 역할 | 우선 문헌 | 배치 판단 |
|---|---|---|
| 도시 단기 수요예측 | [2], [3], [15] | 핵심. 음식배달과 택배 완료 이벤트의 차이를 명시 |
| 데이터와 수거·배송 과정 | [1], 선택적으로 [18] | 서론·데이터 절 중심 |
| 날씨 정보·특성의 조건부 가치 | [2], [4], [5], [7] | 개선 사례와 개선되지 않은 사례를 함께 설명 |
| 입력 표현·특성 설계 | [6], [29], 조건부 [24], 선택 [25] | 날씨 이진화의 일반적 우월성으로 확대하지 않음 |
| tabular 모델 선택 | [14] | 비교 문헌으로 간결하게 활용 |
| 모델과 구현 출처 | [8], [9], [10], [11] | §3.3 중심, HGB 공식 문서 보완 |
| 해석 방법과 한계 | [12], [31], TabNet에는 [11] | §3.3·§4.3·§5에 배치 |
| 예측 지표 | [13], 선택 [30] | 평가 절 중심 |
| 시간 변화와 평가 설계 | 선택 [27], [28] | 실제 수행한 단일 분할과 rolling 평가 구분 |
| 현재 제외·우선순위 낮음 | [19], [20], [21], [22], [23], [26], [32] | 간접성·중복성·원문 미확보에 따라 판단 |
| 원문 확보 후 판단 | [16], [17] | 제목만으로 핵심 선행연구에 포함하지 않음 |

## 5. 남은 원문 확인

재작성에 가장 큰 영향을 주는 본문 미확보 문헌은 **[4], [5], [7], [15]**다. 이 네 편은 주제상 적합성이 높지만, 특히 날씨 변수의 실제 변환 방식과 평가 프로토콜을 확인해야 gap 문장을 더 정확하게 쓸 수 있다.

**[16], [17], [19], [21]**은 정확한 출판본 확보가 필요하다. [16]은 완전한 개별 논문 식별부터, 나머지는 올바른 학회·DOI를 기준으로 확인해야 한다. **[9], [23], [26]**도 본문 검토가 남아 있고, [3], [18], [22], [28]은 본문 발췌 범위의 확인으로 세부 실험 전반을 검증한 것은 아니다.

현재 확인한 증거만으로도 MASE 인용 오류, [3]의 저자 오류, 다수 서지 오류, 기존 날씨 특성 연구의 과도한 축소는 수정 필요하다고 판단할 수 있다. 다만 “32편 모두 원문 확인 완료”나 “기존 연구에 동일한 비교가 전혀 없다”라는 결론은 내리지 않는다.
