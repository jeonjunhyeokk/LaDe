# Section 4.2 / Table 5: TabNet 임계값 실험

## 실험 범위

Pickup·delivery의 1일 수요에 대해 기존 Table 5와 같은 243개 임계값 조합을
TabNet으로 평가한다. Seed는 42, 7, 2024이며, 기본 비교의 seedfix 학습 함수를
그대로 불러 쓴다. 기존 실험 결과와 Word 원고는 수정하지 않는다.

| 시간별 지표 | 임계값 후보 | 판정 |
|---|---|---|
| Heavy rain | 3, 5, 8 mm | precip ≥ threshold |
| Hot | 28, 30, 32 °C | temp > threshold |
| Humid | 75, 80, 85% | humidity ≥ threshold |
| Windy | 15, 20, 25 km/h | wind ≥ threshold |
| Cloudy | 70, 80, 90% | cloudcover ≥ threshold |

`is_rainy`는 기존 코드대로 `precip > 0`으로 고정한다. 시간별 이진 지표는
일별 평균(해당 상태가 나타난 시간의 비율)으로 집계한다. 기본 임계값은
5 mm / 30 °C / 80% / 20 km/h / 80%이며 grid의 run 122이다.

- Binary: 243개 조합 × 3 seed × 2 과제 = **1,458회 학습**.
- Raw: 과제·seed별 한 번씩 **6회 학습**, 총 **1,464회**.
- 임계값을 바꿀 때마다 표본 순서, 수요, raw·이력·달력·범주형 입력이 기준과
  정확히 같은지 검사한다. 다르면 중단하여 잘못된 raw 기준 재사용을 막는다.
- 데이터 분할: 동일한 시간순 70% / 15% / 15%, lag 1440·10080분,
  rolling 없음, official calendar, 학습 자료에만 StandardScaler 적합.
- TabNet: n_d=n_a=16, n_steps=4, gamma=1.3, lambda_sparse=1e-4,
  learning rate=0.02, max epochs=150, patience=25, batch=2048,
  virtual batch=256. Validation MSE로 early stopping한다.
- Python·NumPy·PyTorch seed 및 cuDNN 설정은 기존 seedfix 함수를 따른다.
  기본 실행은 **CPU, torch threads=4**로 이전 실제 학습 환경에 맞췄다.

## 원격 서버 실행 (seedfix와 같은 환경)

HGB·XGBoost와 같은 데이터·분할·grid로 비교하고, TabNet은 seedfix를 실행한 서버와
Python을 그대로 쓴다. 새 venv나 패키지 설치는 하지 않는다. seedfix 기록 기준:
host `algorithm-System-Product-Name`, anaconda Python 3.9, torch `2.8.0+cpu`, threads 4.

```bash
tar -xzf tabnet_threshold_seedfixenv_remote_20261111.tar.gz
cd TabNetThreshold
sha256sum -c BUNDLE_SHA256SUMS.txt
mkdir -p logs
nohup bash scripts/run_tabnet_threshold_remote.sh > logs/run_all.log 2>&1 &
tail -f logs/run_all.log      # Ctrl-C로 보기만 종료(실험은 계속됨)
```

`nohup: 입력 무시` 메시지는 정상이다. 스크립트는 다음 순서로 진행하며 문제가 있으면 멈춘다.

1. 환경 확인: torch 버전과 thread 수가 seedfix 기록과 다르면 중단한다.
   seedfix를 돌린 Python이 `python3`가 아니면 `PYTHON_BIN=/home/algorithm/anaconda3/bin/python`처럼 지정한다.
2. 자동 점검 6개.
3. Smoke 4 fits(2 epochs, 별도 폴더, 논문에 쓰지 않음).
4. 기본 임계값 12 fits를 정식 설정으로 학습해 seedfix MAE와 비교한다.
   12개 모두 차이가 1e-9 이하가 아니면 **전체 grid를 시작하지 않고 중단**한다.
   이때 `archive/tabnet_threshold_seedfix_20261111/summary/seedfix_comparison.csv`와
   `RUN_CONFIG.json`을 가져온다.
5. 전체 grid: binary 1,458 fits(기본 임계값 6 fits는 4단계 결과 재사용) + raw 6 fits.
6. 완료되면 `tabnet_threshold_results_20261111.tar.gz`를 만든다. 이 파일만 가져오면 된다.

중단되면 같은 nohup 명령을 다시 실행한다. 끝난 fit은 건너뛰고 이어서 학습한다.
진행 확인:

```bash
tail -n 30 logs/run_all.log
cat archive/tabnet_threshold_seedfix_20261111/summary/STATUS.json
```

예상 소요 시간은 4단계가 끝난 뒤 `summary/metrics_by_run.csv`의
`elapsed_seconds` 평균 × 1,452로 어림한다.

## 중단·재개와 요약 재생성

같은 명령으로 다시 실행하면 완료한 **seed별 fit**을 건너뛴다.
중단 시점에 학습 중이던 fit만 처음부터 다시 학습한다. 결과는 임시 파일에
쓴 후 원자적으로 교체한다. 동일 output root의 동시 실행은 차단한다.
코드·데이터·환경·threads·device가 달라지면 기존 결과에 이어 쓰지 않는다.
새 조건은 `--output-root archive/새이름`으로 분리한다.

과제별 순차 실행도 가능하다(같은 output root 사용).

```bash
python3 -u scripts/run_tabnet_threshold_sensitivity.py --target pickup
python3 -u scripts/run_tabnet_threshold_sensitivity.py --target delivery
```

학습 없이 요약만 다시 만들려면, 학습 프로세스 종료 후 실행한다.

```bash
python3 scripts/run_tabnet_threshold_sensitivity.py --only-summarize
```

## Table 5용 결과

본실험 출력: `archive/tabnet_threshold_seedfix_20261111/`

| 파일 | 내용 |
|---|---|
| `summary/STATUS.json` | 과제별 raw/binary 학습 수, 완료 조합 수 |
| `summary/table5_all_models.md` | HGB → XGBoost → TabNet 순으로 정렬한 6행 표 |
| `summary/table5_all_models.csv` | 위 표의 반올림 전 수치 |
| `summary/table5_tabnet.csv` | 새 TabNet 결과 2행 |
| `summary/combinations.csv` | 조합별 MAE·paired ΔMAE의 seed 평균과 SD |
| `summary/paired_by_seed.csv` | 모든 조합·seed의 binary−raw MAE 및 WAPE 차이 |
| `summary/seed_summary.csv` | seed별 개선 비율과 ΔMAE 분포 |
| `summary/metrics_by_run.csv` | 완료한 모든 fit의 오차·표본 수·시간 |
| `summary/seedfix_comparison.csv` | 기본 임계값의 raw/binary와 기존 seedfix 비교 |
| `RUN_CONFIG.json`, `*/DATASET_CHECK.json` | 설정·환경·파일 hash·표본·분할 정보 |
| `*/raw/seed_*.json`, `*/grid/*/seed_*.json` | 재시작에 쓰는 개별 학습 결과 |

Table 5는 **두 과제 모두 243개 조합 × 3 seed가 끝난 경우에만** 생성한다.
진행 중 요약은 완료된 결과만 포함하므로 STATUS를 함께 확인한다.

각 조합에서 같은 seed의 binary−raw MAE를 구한 뒤 세 seed를 평균한다.
이 평균이 음수인 조합의 비율이 Binary over raw이며, Table 5의 평균·중앙값·
최솟값·최댓값은 243개 조합의 평균 ΔMAE에 대한 통계이다. CSV의 `negative_rate`는
0–1, Markdown 표는 %이다. 조합 간 분포와 seed 간 SD는 서로 다른 통계이다.

트리 4행은 **교정된** `archive/reference_revision_20260909/threshold_summary.csv`에서
가져온다. 트리를 재학습하지 않으며 이전 오류가 있던 baseline 요약은 사용하지 않는다.
Test 성능으로 최상의 임계값을 골라 독립적으로 검증된 최적 성능으로 제시하지 않는다.

실험 후 다음 파일을 가져오면 Table 5와 본문을 갱신할 수 있다.

```bash
tar -czf tabnet_threshold_results_20261111.tar.gz archive/tabnet_threshold_seedfix_20261111 logs
```

## 로컬 검증 범위

집계·누락된 seed·중복·재시작·설정 변경 차단·표본 일치·트리 수치 보존을 자동 점검한다.
로컬 smoke와 실제 원격 Linux 환경의 전체 학습은 구분한다. 모델별 체크포인트와
예측 배열은 저장하지 않고, 재현에 필요한 코드·입력·설정 및 fit별 지표를 보관한다.

2026-11-11 로컬 확인: 자동 점검 6개와 두 과제 smoke(4 fits)가 통과했고, 재실행 시
추가 학습 없이 결과를 재사용했다. Pickup smoke의 raw/binary 지표·표본·특성 수는
기존 학습 스크립트를 같은 설정으로 실행한 결과와 일치했다(수치 허용오차 1e-12).
로컬은 macOS / torch 2.12.0이며 4-thread에서 OpenMP(libomp) 오류로 종료되어
smoke 검증은 1-thread로 수행했다. 원격용 torch 2.8.0 CPU·4-thread 설정은
해당 서버에서 smoke로 확인해야 하며, 전체 grid는 로컬에서 실행하지 않았다.
