# Future Research Plan

## Research Questions

1. Delivery generalization: repeat the same binary-weather hypothesis pipeline on
   `delivery` demand tables and compare whether the pickup insight transfers.
2. Short-horizon robustness: test whether the binary weather effect holds at
   30-minute and 1-hour horizons, not only daily or weekly aggregates.
3. Threshold sensitivity: vary the thresholds behind `is_hot`, `is_humid`,
   `is_heavy_rain`, `is_windy`, and `is_cloudy` to check whether the conclusion
   depends on one arbitrary cut point.
4. TabNet stability: increase seed count and tune epoch/patience on an external
   server, then use TabNet feature selection as a model-specific evidence source.
5. Final reporting: present performance comparison, TabNet selection, permutation
   importance, and group-level weather ablation/permutation evidence together.

## Current Binary Criteria

The current binary weather features are created in `scripts/build_weather_features.py`.

| Feature | Rule | Current threshold |
| --- | --- | --- |
| `is_rainy` | `precip > 0` | any positive precipitation |
| `is_heavy_rain` | `precip >= heavy_rain_mm` | `5.0` mm |
| `is_hot` | `temp > hot_c` | `30.0` C |
| `is_humid` | `humidity >= humid_pct` | `80.0` percent |
| `is_windy` | `wind >= windy_kmh` | `20.0` km/h |
| `is_cloudy` | `cloudcover >= cloudy_pct` | `80.0` percent |

The basis for the 0/1 split should be stated as a domain-informed operational
encoding rather than a proven causal boundary. It becomes defensible when the
final report shows that model conclusions are stable across nearby thresholds.

## Step 1: Delivery And Horizon Matrix

Run pickup and delivery, at 30-minute, 1-hour, and 1-day horizons:

```bash
bash scripts/run_weather_future_matrix.sh
```

Useful overrides:

```bash
DATASETS=delivery FREQ_MINUTES_LIST=30,60 bash scripts/run_weather_future_matrix.sh
MODELS=xgboost,hist_gradient_boosting SEEDS=42,7,2024 bash scripts/run_weather_future_matrix.sh
```

Primary output:

```text
archive/weather_binary_future_matrix/overview.csv
```

Read `binary_minus_raw_mae` and `binary_minus_baseline_mae`: negative values mean
the binary representation improved MAE.

## Step 2: Full-Factorial Threshold Sensitivity

Use the full factorial threshold grid for the final paper robustness result:

```text
heavy_rain_mm = 3, 5, 8
hot_c = 28, 30, 32
humid_pct = 75, 80, 85
windy_kmh = 15, 20, 25
cloudy_pct = 70, 80, 90
```

This is `3^5 = 243` threshold combinations per dataset. With both pickup and
delivery, the default wrapper runs `486` threshold configurations.

Dry-run the full grid:

```bash
python3 scripts/run_weather_threshold_sensitivity.py --full-factorial --dry-run
```

Run the server wrapper for pickup and delivery daily demand:

```bash
bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
```

Recommended server defaults:

```bash
MODELS=xgboost,hist_gradient_boosting \
SEEDS=42,7,2024 \
PERMUTATION_REPEATS=0 \
GROUP_PERMUTATION_REPEATS=0 \
bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
```

Split the grid across jobs if needed:

```bash
RUN_ID_START=1 RUN_ID_END=81 DATASETS=pickup bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
RUN_ID_START=82 RUN_ID_END=162 DATASETS=pickup bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
RUN_ID_START=163 RUN_ID_END=243 DATASETS=pickup bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
```

The wrapper passes `--resume`, so rerunning skips threshold combinations whose
`metrics_summary.csv` already exists. After partial jobs finish, regenerate
summary CSVs without refitting:

```bash
python3 scripts/run_weather_threshold_sensitivity.py \
  --full-factorial \
  --only-summarize \
  --output-root archive/weather_threshold_sensitivity_full_factorial/pickup_1440m
```

Primary outputs:

```text
archive/weather_threshold_sensitivity_full_factorial/<dataset>_1440m/threshold_grid.csv
archive/weather_threshold_sensitivity_full_factorial/<dataset>_1440m/threshold_run_status.csv
archive/weather_threshold_sensitivity_full_factorial/<dataset>_1440m/threshold_sensitivity_overview.csv
archive/weather_threshold_sensitivity_full_factorial/<dataset>_1440m/threshold_sensitivity_by_model.csv
archive/weather_threshold_sensitivity_full_factorial/<dataset>_1440m/threshold_sensitivity_by_threshold.csv
```

## Step 3: External TabNet Stability

On the external server, from the repository root:

```bash
python3 -m pip install -r requirements.txt -r requirements-tabnet.txt
DATASET=pickup FREQ_MINUTES=1440 bash scripts/run_tabnet_stability_remote.sh
DATASET=delivery FREQ_MINUTES=1440 bash scripts/run_tabnet_stability_remote.sh
```

For short horizons:

```bash
DATASET=pickup FREQ_MINUTES=30 TABNET_MAX_EPOCHS=150 TABNET_PATIENCE=25 \
  bash scripts/run_tabnet_stability_remote.sh
```

Use `TABNET_DEVICE=cuda` to require GPU, `TABNET_DEVICE=cpu` to force CPU, or
leave the default `TABNET_DEVICE=auto`.

Report stability using `metrics_by_run.csv`, `metrics_summary.csv`, and
`model_feature_importance.csv` from each TabNet output directory.

## Final Report Shape

Recommended sections:

1. Dataset and horizon setup: pickup vs delivery, 30-minute vs 1-hour vs 1-day.
2. Performance comparison: none, raw numeric weather, binary weather, raw plus
   binary weather.
3. Hypothesis support rate: seed/model share where binary beats raw and baseline.
4. TabNet selection: stable top groups/features from `feature_importances_`.
5. Permutation and group evidence: feature-level permutation plus group-level
   weather/categorical/calendar/history importance.
6. Threshold sensitivity: whether the binary-weather conclusion survives nearby
   threshold changes.
7. Limitations: observational prediction evidence, not causal weather effect.
