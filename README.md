# LaDe 날씨 표현 방식 연구

LaDe(Last-mile Delivery) 데이터로 도시 물류 수요(pickup / delivery)를 예측할 때, 날씨를 어떤 형태(None / Raw numeric / Binary / Raw+Binary)로 넣는지가 성능에 주는 영향을 분석한 연구.

- 비교 모델: HistGradientBoosting, XGBoost, TabNet (3 seeds)
- 집계 간격: 30분 / 1시간 / 1일
- 핵심 결론: Binary 날씨 표현은 pickup 1일 수요에서 가장 견고하다(threshold 변경에도 유지). horizon과 delivery로는 일관되게 일반화되지 않으며, 날씨는 수요 이력 위에 얹히는 보조 신호다.
- 최신 실험 요약: `docs/EXPERIMENT_SUMMARY_CURRENT.md`

## 진행 상황 (2026-11-27)

- 논문 영문본(`_EN`) 최종 수정 및 외부 리뷰(peer review) 수령. 리뷰 원문/번역: `LaDe_EN_codex_peer_review_2026-11-27.md`, `LaDe_EN_peer_review_2026-11-27_KO.md`
- 리뷰 주요 지적(후속 과제):
  - 일별 Binary(시간 비율)와 Raw(24시간 평균)의 차이는 인코딩과 시간 집계가 섞여 있음 → 일 최대/최소·분위수 등 분포 보존 baseline 추가 필요
  - threshold 격자(243개) 비교를 `None` 기준선에 대해서도 보고
  - 시드별 MAE 및 시드 일치율 보고 (HGB/TabNet은 1/3 시드에서만 Binary 우세)
  - 모델별 조기 종료/검증 분할 및 L2 학습 vs L1 평가 불일치 정리
  - 순열 중요도를 Raw 단독·Binary 단독 모델에서도 계산
- TabNet threshold sensitivity(seed fix) 결과: `archive/tabnet_threshold_results_20261111/` (로컬 보관, 용량 문제로 일부만 커밋)

## 디렉터리

| 경로 | 내용 |
| --- | --- |
| `src/lade_forecasting/` | 공통 모듈 |
| `scripts/` | 데이터 구축, 학습, threshold 민감도, 문서 생성 스크립트 |
| `tests/` | 테스트 |
| `docs/` | 실험 요약/설계 문서, 그림(`docs/figures/`), 원고 초안 |
| `archive/` | 요약 결과(CSV/JSON/PNG)와 `archive/README.md` |
| `LaDe_EN_*peer_review*.md` | 외부 리뷰 및 한글 번역 |
| `lade_power_exogenous_lab_meeting.pptx` | 랩 미팅 자료 |

저장소에 포함하지 않는 것(`.gitignore`): LaDe 원본 데이터(`pickup/`, `delivery/`, `trajectory/`, `roads.csv`, `*_five_cities.csv`), 대용량 수요 테이블/번들(`archive/demand_*`, `*bundle*`, `*.tar.gz`), 가상환경, `_workspace/`, 로그, 한글 원고 docx.

## 타임라인

| 시기 | 작업 | 주요 스크립트 |
| --- | --- | --- |
| 2026-03 | XGBoost / 도시 baseline | `inspect_lade.py`, `build_demand_table.py`, `train_xgboost_baseline.py`, `train_city_vector_baseline.py` |
| 2026-04~05 | Open-Meteo 날씨 수집, 날씨 ablation | `fetch_openmeteo_weather.py`, `build_weather_features.py`, `train_xgboost_weather_ablation.py` |
| 2026-05 | 달력·외생변수 ablation | `train_calendar_weather_ablation.py`, `train_power_exogenous_ablation.py` |
| 2026-06 | TabNet, Binary 날씨 가설 | `train_weather_binary_hypothesis.py`, `run_weather_future_matrix.sh`, `run_tabnet_stability_remote.sh` |
| 2026-06~09 | threshold 민감도 (OFAT → 전 조합) | `run_weather_threshold_sensitivity.py`, `run_weather_threshold_sensitivity_full_factorial.sh` |
| 2026-09 | 원고/참고문헌 수정 | `create_*_docx.py`, `rerun_reference_revision.py`, `write_reference_revision_docx.py` |
| 2026-11 | TabNet threshold(seed fix) 재실험, 외부 리뷰 | `requirements-tabnet-threshold.txt`, `docs/README_TABNET_THRESHOLD.md` |

## 실행

```bash
pip install -r requirements.txt          # 기본 실험
pip install -r requirements-tabnet.txt   # TabNet 실험
```

스크립트는 저장소 루트에서 실행하며, 산출물 경로는 `archive/` 기준으로 하드코딩되어 있다. 원본 LaDe 데이터는 저장소에 없으므로 별도로 내려받아 `pickup/`, `delivery/`에 배치해야 한다.
