#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
MODE="${1:-help}"

run_inspect() {
  "$PYTHON_BIN" scripts/inspect_lade.py --data-root . --output archive/schema_summary.json
}

run_build_demand() {
  "$PYTHON_BIN" scripts/build_demand_table.py --source pickup --interval 10min --data-root . --output-dir archive --no-aoi
  "$PYTHON_BIN" scripts/build_demand_table.py --source pickup --interval 30min --data-root . --output-dir archive --no-aoi
  "$PYTHON_BIN" scripts/build_demand_table.py --source pickup --interval 1h --data-root . --output-dir archive --no-aoi
  "$PYTHON_BIN" scripts/build_demand_table.py --source delivery --interval 30min --data-root . --output-dir archive --no-aoi
}

run_region_baselines() {
  "$PYTHON_BIN" scripts/train_xgboost_baseline.py --input archive/demand_pickup_30min_no_aoi.csv --freq-minutes 30 --lag-minutes 30,60,90,1440,10080 --rolling-minutes 90,1440 --run-name region_30min_default

  "$PYTHON_BIN" scripts/train_xgboost_baseline.py --input archive/demand_pickup_30min_no_aoi.csv --freq-minutes 30 --lag-minutes 30,60,90,1440,10080 --rolling-minutes none --run-name region_30min_lag_only
  "$PYTHON_BIN" scripts/train_xgboost_baseline.py --input archive/demand_pickup_30min_no_aoi.csv --freq-minutes 30 --lag-minutes none --rolling-minutes 90,1440 --run-name region_30min_rolling_only
  "$PYTHON_BIN" scripts/train_xgboost_baseline.py --input archive/demand_pickup_30min_no_aoi.csv --freq-minutes 30 --lag-minutes 30,60,90,1440,10080 --rolling-minutes 90,1440 --run-name region_30min_lag_rolling

  "$PYTHON_BIN" scripts/train_xgboost_baseline.py --input archive/demand_pickup_10min_no_aoi.csv --freq-minutes 10 --lag-minutes 10,30,60 --rolling-minutes none --run-name lagonly_10_30_60
  "$PYTHON_BIN" scripts/train_xgboost_baseline.py --input archive/demand_pickup_10min_no_aoi.csv --freq-minutes 10 --lag-minutes 10,30,60,1440 --rolling-minutes none --run-name lagonly_10_30_60_1d
  "$PYTHON_BIN" scripts/train_xgboost_baseline.py --input archive/demand_pickup_10min_no_aoi.csv --freq-minutes 10 --lag-minutes 10,30,60,1440,10080 --rolling-minutes none --run-name lagonly_10_30_60_1d_7d
  "$PYTHON_BIN" scripts/train_xgboost_baseline.py --input archive/demand_pickup_10min_no_aoi.csv --freq-minutes 10 --lag-minutes 10,30,60,1440,10080 --rolling-minutes 10080 --run-name lagonly_10_30_60_1d_7d_plus_roll7d
}

run_city_vector() {
  "$PYTHON_BIN" scripts/train_city_vector_baseline.py \
    --pickup-input archive/demand_pickup_30min_no_aoi.csv \
    --delivery-input archive/demand_delivery_30min_no_aoi.csv \
    --freq-minutes 30
}

run_weather_data_centric() {
  "$PYTHON_BIN" scripts/train_xgboost_weather_ablation.py \
    --demand-input archive/demand_pickup_1w_no_aoi.csv \
    --weather-input archive/city_weather_hourly_features.csv \
    --freq-minutes 10080 \
    --lag-minutes 10080 \
    --rolling-minutes none \
    --run-prefix weather_ablation_pickup_1w \
    --models xgboost,hist_gradient_boosting,random_forest \
    --include-naive-baselines
}

run_t1_t2_calendar_weather() {
  "$PYTHON_BIN" scripts/train_calendar_weather_ablation.py \
    --demand-input archive/demand_pickup_1d_no_aoi.csv \
    --weather-input archive/city_weather_hourly_features.csv \
    --freq-minutes 1440 \
    --lag-minutes 1440,10080 \
    --rolling-minutes none \
    --run-prefix calendar_weather_pickup_1d \
    --weather-combos raw,binary,all \
    --models hist_gradient_boosting \
    --include-naive-baselines

  "$PYTHON_BIN" scripts/train_calendar_weather_ablation.py \
    --demand-input archive/demand_pickup_1w_no_aoi.csv \
    --weather-input archive/city_weather_hourly_features.csv \
    --freq-minutes 10080 \
    --lag-minutes 10080 \
    --rolling-minutes none \
    --run-prefix calendar_weather_pickup_1w \
    --weather-combos raw,binary,all \
    --models hist_gradient_boosting \
    --include-naive-baselines
}

run_t1_t2_model_comparison() {
  "$PYTHON_BIN" scripts/train_calendar_weather_ablation.py \
    --demand-input archive/demand_pickup_1d_no_aoi.csv \
    --weather-input archive/city_weather_hourly_features.csv \
    --freq-minutes 1440 \
    --lag-minutes 1440,10080 \
    --rolling-minutes none \
    --run-prefix t1_t2_pickup_1d_models \
    --weather-combos raw,binary \
    --models xgboost,random_forest,hist_gradient_boosting \
    --include-naive-baselines

  "$PYTHON_BIN" scripts/train_calendar_weather_ablation.py \
    --demand-input archive/demand_pickup_1w_no_aoi.csv \
    --weather-input archive/city_weather_hourly_features.csv \
    --freq-minutes 10080 \
    --lag-minutes 10080 \
    --rolling-minutes none \
    --run-prefix t1_t2_pickup_1w_models \
    --weather-combos raw,binary \
    --models xgboost,random_forest,hist_gradient_boosting \
    --include-naive-baselines
}

run_weather_binary_hypothesis() {
  bash scripts/run_weather_binary_hypothesis.sh
}

run_t1_t2_t3_model_comparison() {
  "$PYTHON_BIN" scripts/train_calendar_weather_ablation.py \
    --demand-input archive/demand_pickup_1d_no_aoi.csv \
    --weather-input archive/city_weather_hourly_features.csv \
    --air-quality-input archive/city_air_quality_hourly_features.csv \
    --freq-minutes 1440 \
    --lag-minutes 1440,10080 \
    --rolling-minutes none \
    --run-prefix t1_t2_t3_pickup_1d_models \
    --weather-combos raw,binary \
    --air-quality-combos raw,binary,all \
    --models xgboost,random_forest,hist_gradient_boosting \
    --include-naive-baselines

  "$PYTHON_BIN" scripts/train_calendar_weather_ablation.py \
    --demand-input archive/demand_pickup_1w_no_aoi.csv \
    --weather-input archive/city_weather_hourly_features.csv \
    --air-quality-input archive/city_air_quality_hourly_features.csv \
    --freq-minutes 10080 \
    --lag-minutes 10080 \
    --rolling-minutes none \
    --run-prefix t1_t2_t3_pickup_1w_models \
    --weather-combos raw,binary \
    --air-quality-combos raw,binary,all \
    --models xgboost,random_forest,hist_gradient_boosting \
    --include-naive-baselines
}

run_t3_air_quality_data() {
  "$PYTHON_BIN" scripts/fetch_quotsoft_air_quality.py \
    --start-date 2020-05-01 \
    --end-date 2020-10-31 \
    --output archive/city_air_quality_hourly_raw.csv
  "$PYTHON_BIN" scripts/build_air_quality_features.py \
    --input archive/city_air_quality_hourly_raw.csv \
    --output archive/city_air_quality_hourly_features.csv
}

run_t1_t2_visuals() {
  MPLBACKEND=Agg MPLCONFIGDIR=/private/tmp "$PYTHON_BIN" scripts/plot_model_comparison.py
  MPLBACKEND=Agg MPLCONFIGDIR=/private/tmp "$PYTHON_BIN" scripts/plot_t1_t2_calendar_weather.py
  "$PYTHON_BIN" scripts/create_t1_t2_lab_meeting_ppt.py
}

run_power_exogenous() {
  "$PYTHON_BIN" scripts/train_power_exogenous_ablation.py
  MPLBACKEND=Agg MPLCONFIGDIR=/private/tmp "$PYTHON_BIN" scripts/plot_power_exogenous_ablation.py
  "$PYTHON_BIN" scripts/create_t1_t2_lab_meeting_ppt.py
}

run_visualize() {
  "$PYTHON_BIN" scripts/plot_experiment_summary.py
}

run_curate_archive() {
  "$PYTHON_BIN" scripts/curate_archive.py
}

run_all() {
  run_inspect
  run_build_demand
  run_region_baselines
  run_city_vector
  run_visualize
}

case "$MODE" in
  inspect) run_inspect ;;
  build-demand) run_build_demand ;;
  region-baselines) run_region_baselines ;;
  city-vector) run_city_vector ;;
  weather-data-centric) run_weather_data_centric ;;
  t1-t2-calendar-weather) run_t1_t2_calendar_weather ;;
  t1-t2-model-comparison) run_t1_t2_model_comparison ;;
  weather-binary-hypothesis) run_weather_binary_hypothesis ;;
  t1-t2-t3-model-comparison) run_t1_t2_t3_model_comparison ;;
  t3-air-quality-data) run_t3_air_quality_data ;;
  t1-t2-visuals) run_t1_t2_visuals ;;
  power-exogenous) run_power_exogenous ;;
  visualize) run_visualize ;;
  curate-archive) run_curate_archive ;;
  all) run_all ;;
  *)
    cat <<'EOF'
Usage: bash scripts/run_experiment_suite.sh <mode>

Modes:
  inspect           Run dataset/schema inspection
  build-demand      Build pickup/delivery demand tables used so far
  region-baselines  Run region-level XGBoost experiments used so far
  city-vector       Run 5-city delivery vector baseline
  weather-data-centric
                    Run weather-aware data-centric model comparison
  t1-t2-calendar-weather
                    Run cumulative T0/T1/T2 calendar and weather ablations
  t1-t2-model-comparison
                    Run T1/T2 model panel with XGBoost, RF, HGB, and naive baselines
  weather-binary-hypothesis
                    Test raw numeric weather vs binary weather representation hypothesis
  t1-t2-t3-model-comparison
                    Run T1/T2/T3 model panel with AQI extensions
  t3-air-quality-data
                    Fetch/build T3 air-quality feature tables
  t1-t2-visuals
                    Build T1/T2 figures and lab-meeting PPT
  power-exogenous
                    Run power-demand exogenous ablation and rebuild combined PPT
  visualize         Generate matplotlib summary figures
  curate-archive    Merge useful outputs and remove noisy run artifacts
  all               Run the full workflow in order
EOF
    ;;
esac
