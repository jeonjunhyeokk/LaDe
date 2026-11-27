# Reference 원고 재실험 및 수정 기록

2026-09-09 · 기준: [전체 검토](../reference-final-review-2026-09-09/review.md)

수정본: [Word](../전준혁_LADE_수정본(Reference_재실험반영).docx) · [PDF](../전준혁_LADE_수정본(Reference_재실험반영).pdf) · [전체 수정 본문](revised-manuscript.md)

원본 `전준혁_LADE_수정중(Reference).docx`는 수정하지 않았다. 원본 SHA-256은 `3c0879249d04f1b57e509c3745666bdd5b7077670f0ba26d9754a0eabaadef92`이며 작업 후에도 일치한다.

## 실제로 다시 실행한 실험

총 **1,524회 모델 학습**을 완료했다. 실행 단위별 결과는 `archive/reference_revision_20260909/fits/`에 저장하였다.

| 항목 | 새 학습 횟수 | 처리 |
|---|---:|---|
| 일 단위 기본 비교 | 48 | 집하·배송 × HGB·XGBoost × 4개 표현 × 3개 seed. 기존 기본 성능을 수치 오차 범위에서 재현했다. |
| XGBoost 임계값 전체 비교 | 1,458 | 집하·배송 × 243개 조합 × 3개 seed. 누락 조합을 포함해 전부 같은 환경에서 다시 학습했다. |
| HGB 임계값 보완·재현 점검 | 18 | 두 수요 유형의 양 끝 조합과 기본 조합을 각 3개 seed로 재실행했다. 집하 첫 조합의 seed 누락을 보완했다. |
| 공동 그룹 순열 중요도 | 위 48회에 포함 | raw plus binary의 12개 모델·seed에서 5개 그룹을 각각 20회 교란하여 1,200회 평가했다. |

새 그룹 중요도는 한 그룹의 모든 열에 같은 행 순열을 적용한다. 그룹 내부의 수요 lag 관계와 one-hot 조합을 보존하며 **test** 자료에서 계산했다. 시간·지역 또는 그룹 간 관계까지 보존하는 조건부 중요도는 아니다.

HGB 임계값의 나머지 480개 수요 유형·조합은 기존 결과를 유지했다. 저장된 개별 결과에서 seed 42, 7, 2024의 존재를 확인했고, 재실행한 점검 조합은 기존 결과와 일치했다. 기존 XGBoost 기본 성능과 임계값 기준값이 달랐던 과거 원인은 확정하지 못했으므로 추정 원인을 논문에 쓰지 않았다. 이번 XGBoost 전체 재실행에서는 기본 비교와 동일한 raw 기준값을 사용했다.

30분·1시간의 기본 성능과 TabNet 15-seed 결과는 기존 저장값을 유지했다. 네 개 단기 과제는 전처리를 다시 실행하여 실제 train/validation/test 경계와 행 수를 확인했다. TabNet의 평균 성능과 paired seed 비교는 기존 검토에서 저장 결과와 일치한 항목으로, 이번에 새로 60회 학습했다고 보고하지 않았다.

## 바뀐 주요 결과

| 일 단위 임계값 비교 | 조합 수 | Binary가 raw보다 낮은 MAE인 비율 | 평균 ΔMAE |
|---|---:|---:|---:|
| Pickup / HGB | 243 | 96.7% | -0.462 |
| Pickup / XGBoost | 243 | 100.0% | -1.497 |
| Delivery / HGB | 243 | 15.6% | +0.306 |
| Delivery / XGBoost | 243 | **97.9%** | **-0.757** |

모든 조합은 세 seed 평균이며, 비율은 해당 임계값 grid 안의 비교 결과다. 통계적 유의확률을 의미하지 않는다. Delivery XGBoost의 기존 ‘모든 조합에서 개선’은 유지할 수 없어 수정했다.

기본 비교의 Pickup 일 단위 binary−raw MAE는 두 모델 평균 **-0.817113**으로 재현되었다. 다만 none 대비 개선은 XGBoost에서만 확인되었다. HGB는 none보다 오차가 컸다.

공동 그룹 순열로 다시 계산한 Pickup XGBoost의 binary 중요도는 **+0.216222**이며, Delivery HGB의 calendar 중요도는 **-0.089272**다. 중요도 표 전체를 새 결과로 대체했으므로 이 숫자를 이전의 독립 열 교란 결과와 혼합하지 않았다.

## Review 항목별 반영

| 검토 항목 | 조치와 반영 위치 |
|---|---|
| 일 단위 binary 정의 오류 | 시간별 0/1 지표의 평균, 즉 상태가 나타난 시간의 비율로 정의했다. 초록·Introduction·§3.2·Discussion·Conclusion에 반영했다. |
| 순수 이진화 효과라는 과도한 설명 | 일 단위 비교에는 원시 값의 평균·합계와 상태 비율이라는 시간적 요약 차이도 포함됨을 명시했다. |
| 사후 기상 정보와 사전 예측 혼동 | Open-Meteo Historical Weather API, 좌표·시간대·결합 방식을 기재했다. 대상 구간의 과거 기상 자료를 이용한 조건부 비교이며 실제 발행 예보 검증은 수행하지 않았다고 명시했다. |
| horizon의 의미 | 30분·1시간·1일을 우선 수요 집계 간격으로 정의했다. 예측 발행 시점으로부터의 정확한 lead time이라고 주장하지 않는다. |
| 임계값 누락·기준값 불일치 | 위 재실험으로 보완하고 Table 5와 관련 본문을 재작성했다. |
| 그룹 중요도 구현·평가 집합 | 공동 순열·test·20회·3 seeds로 다시 계산하여 §4.3과 Table 6, Fig. 1을 교체했다. |
| 독립적 기여·인과 해석 | 중요도를 학습된 모델의 입력 활용 양상으로 제한하고 raw와 binary의 정보 공유 및 교란 방법의 한계를 명시했다. |
| AOI 설명 | 원자료 AOI 수와 모델의 도시·지역 집계를 구분했다. 상수 aoi_id='all'은 공간 차이를 제공하지 않음을 밝혔다. |
| 모델·전처리 재현 정보 | lag/rolling, 달력, one-hot, 분할 날짜·행 수, 주요 학습 설정·버전과 seed를 추가했다. |
| MASE 구현 문제 | 핵심 결과에 사용하지 않는 MASE를 논문 보고 대상에서 제외했다. 기존 코드의 MASE 구현을 고쳤다고 주장하지 않는다. |
| Table 2 누락 | windy와 cloudy, 시간별 강수량 단위를 추가했다. |
| 표 번호 누락·중복 | 절대 MAE 표를 Table 3으로 추가하고 Table 1–8을 연속 번호로 정리했다. 기존 TabNet 두 표는 Table 7·8로 유지했다. |
| 결과 제시 순서 | 기본 성능 → 임계값 민감도 → 그룹 중요도 → TabNet 순으로 정리했다. |
| Fig. 3·4 중복 | Fig. 3은 절대 MAE, Fig. 4는 none 대비 WAPE 차이로 역할을 나눴다. |
| TabNet 비교 방향 | 각 행의 앞 표현−뒤 표현으로 ΔMAE와 negative rate를 설명했다. RQ3의 TabNet 범위를 Pickup 일 단위로 한정했다. |
| Fig. 5 | 15 seeds의 mean ± SD를 표시했다. SD 막대의 음수 하한은 실제 음수 중요도라는 뜻이 아니다. |
| MAE·WAPE 해석 | 동일 표본에서는 순위가 같음을 밝혀 두 지표를 독립적 검증 근거로 제시하지 않았다. |
| Discussion·Conclusion | 조건부 효과, 상태 비율, 실제 예보 검증·운영 비용 평가의 필요성을 중심으로 재작성하고 관련 선행연구를 연결했다. |
| 서지 오류·부적합 인용 | 확인된 저자·권호·페이지·DOI를 수정하고 아래와 같이 문헌 구성을 정리했다. |
| 편집 주석·양식 | 수정본의 주석과 형광 표시를 정리했다. 원문의 스타일·페이지 설정을 보존하고 표 배치 및 캡션 연결만 조정했다. |

## 참고문헌 처리

원래 [16], [17], [19], [21]의 불확실하거나 부적합한 논문 인용을 제외했다. 데이터·구현 출처를 명확히 하기 위해 Open-Meteo Historical Weather API와 scikit-learn 1.8 HGB 공식 문서를 추가하여 **총 30개 참고문헌**으로 정리했다. 본문 인용도 함께 다시 번호를 부여했다. [번호 대응표](reference-number-map.json)는 기존 번호와 새 번호를 연결한다. 단, 기존 번호 16·17은 기존 논문을 유지한 것이 아니라 공식 문서로 대체한 번호다.

이전 검토에서 확인된 Yu의 저자, Shwartz-Ziv와 Armon의 페이지, Crivellari의 출판정보, DCAI 저자, Nathan의 저자·article 번호, Wang의 학회·저자·DOI, Soleimani의 권·article 번호·DOI, Hirano와 Wright의 연도·권호·DOI, Koutsandreas의 권호·페이지 등을 수정했다.

이번 작업이 모든 참고문헌의 전문을 새로 전수 독해한 것은 아니다. 문헌별 전문·관련 본문·초록·서지 확인 범위는 [이전 전체 검토](../reference-final-review-2026-09-09/review.md)와 [32편 인용 검토](../reference-audit-2026-09-09/review.md)에 따른다. 미확인 출판정보를 확정된 사실처럼 보충하지 않았다.

## 결과와 검증 파일

- 재실험 환경·입력과 코드 해시: [ENVIRONMENT.json](../../archive/reference_revision_20260909/ENVIRONMENT.json)
- 기본 성능 재현 및 HGB 점검: [replication_checks.json](../../archive/reference_revision_20260909/replication_checks.json)
- 전체 기본 성능 행렬: [main_matrix_summary.csv](../../archive/reference_revision_20260909/main_matrix_summary.csv)
- 수정된 972개 임계값 결과와 출처: [threshold_grid_corrected.csv](../../archive/reference_revision_20260909/threshold_grid_corrected.csv)
- 공동 그룹 중요도: [joint_group_importance_summary.csv](../../archive/reference_revision_20260909/joint_group_importance_summary.csv)
- 날짜·행 수 검증: [split-details.csv](split-details.csv), [subdaily-splits-verified.csv](subdaily-splits-verified.csv)
- 문서·수치 검증: [validation-results.json](validation-results.json)
- 서식 보존 점검: [format-preservation.json](format-preservation.json)
- Word PDF 페이지 점검: [pdf-page-check.json](pdf-page-check.json), `render/`의 페이지별 축소 이미지
- 새 그림: `docs/figures/reference-revision-2026-09-09/`의 SVG 및 PNG

재실험 및 조립 코드는 `scripts/rerun_reference_revision.py`, `scripts/summarize_reference_revision.py`, `scripts/build_reference_revision_figures.py`, `scripts/write_reference_revision_docx.py`에 있으며, 최종 근거 점검은 `scripts/validate_reference_revision.py`로 실행한다. 기존 학습 스크립트와 실험 결과 폴더는 덮어쓰지 않았다.

최종 PDF 20쪽을 Word에서 생성하여 모든 페이지를 시각적으로 확인했다. 표·그림의 잘림과 캡션 배치를 정리했으며, 본문·참고문헌의 흐름에 따라 페이지 수는 원본과 달라질 수 있다. 글꼴·스타일 정의와 용지·여백 설정은 원본과 동일하다. 모든 새 Python 스크립트의 구문 검사와 원본·수정본 체크섬 검사도 통과했다.
