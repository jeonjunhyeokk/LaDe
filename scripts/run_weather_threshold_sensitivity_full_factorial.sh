#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
export MPLBACKEND="${MPLBACKEND:-Agg}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/matplotlib}"
export LOKY_MAX_CPU_COUNT="${LOKY_MAX_CPU_COUNT:-8}"

DATASETS="${DATASETS:-pickup,delivery}"
OUTPUT_ROOT="${OUTPUT_ROOT:-archive/weather_threshold_sensitivity_full_factorial}"
RAW_WEATHER_INPUT="${RAW_WEATHER_INPUT:-archive/city_weather_hourly_raw.csv}"
FREQ_MINUTES="${FREQ_MINUTES:-1440}"
LAG_MINUTES="${LAG_MINUTES:-1440,10080}"
ROLLING_MINUTES="${ROLLING_MINUTES:-none}"
CALENDAR_LEVEL="${CALENDAR_LEVEL:-official}"
MODELS="${MODELS:-xgboost,hist_gradient_boosting}"
SEEDS="${SEEDS:-42,7,2024}"
PERMUTATION_REPEATS="${PERMUTATION_REPEATS:-0}"
GROUP_PERMUTATION_REPEATS="${GROUP_PERMUTATION_REPEATS:-0}"
SKIP_PLOTS="${SKIP_PLOTS:-1}"
GRID="${GRID:-heavy_rain_mm=3,5,8;hot_c=28,30,32;humid_pct=75,80,85;windy_kmh=15,20,25;cloudy_pct=70,80,90}"
RUN_ID_START="${RUN_ID_START:-}"
RUN_ID_END="${RUN_ID_END:-}"
MAX_RUNS="${MAX_RUNS:-}"
EXTRA_ARGS="${EXTRA_ARGS:-}"

IFS=',' read -r -a DATASET_ARRAY <<< "$DATASETS"

for dataset in "${DATASET_ARRAY[@]}"; do
  dataset="$(echo "$dataset" | xargs)"
  demand_input="archive/demand_${dataset}_1d_no_aoi.csv"
  if [[ ! -f "$demand_input" ]]; then
    echo "Missing demand input: $demand_input" >&2
    exit 1
  fi

  output_dir="${OUTPUT_ROOT}/${dataset}_${FREQ_MINUTES}m"
  cmd=(
    "$PYTHON_BIN" scripts/run_weather_threshold_sensitivity.py
    --full-factorial
    --resume
    --demand-input "$demand_input"
    --raw-weather-input "$RAW_WEATHER_INPUT"
    --output-root "$output_dir"
    --freq-minutes "$FREQ_MINUTES"
    --lag-minutes "$LAG_MINUTES"
    --rolling-minutes "$ROLLING_MINUTES"
    --calendar-level "$CALENDAR_LEVEL"
    --models "$MODELS"
    --seeds "$SEEDS"
    --permutation-repeats "$PERMUTATION_REPEATS"
    --group-permutation-repeats "$GROUP_PERMUTATION_REPEATS"
    --grid "$GRID"
    --python-bin "$PYTHON_BIN"
  )

  if [[ "$SKIP_PLOTS" == "1" || "$SKIP_PLOTS" == "true" ]]; then
    cmd+=(--skip-plots)
  fi

  if [[ -n "$RUN_ID_START" ]]; then
    cmd+=(--run-id-start "$RUN_ID_START")
  fi
  if [[ -n "$RUN_ID_END" ]]; then
    cmd+=(--run-id-end "$RUN_ID_END")
  fi
  if [[ -n "$MAX_RUNS" ]]; then
    cmd+=(--max-runs "$MAX_RUNS")
  fi

  echo "Running full-factorial threshold sensitivity: dataset=${dataset} output=${output_dir}"
  # shellcheck disable=SC2086
  "${cmd[@]}" $EXTRA_ARGS
done

cat <<EOF
Finished threshold sensitivity full-factorial run.

Main outputs:
  ${OUTPUT_ROOT}/<dataset>_${FREQ_MINUTES}m/threshold_grid.csv
  ${OUTPUT_ROOT}/<dataset>_${FREQ_MINUTES}m/threshold_run_status.csv
  ${OUTPUT_ROOT}/<dataset>_${FREQ_MINUTES}m/threshold_sensitivity_overview.csv
  ${OUTPUT_ROOT}/<dataset>_${FREQ_MINUTES}m/threshold_sensitivity_by_model.csv
  ${OUTPUT_ROOT}/<dataset>_${FREQ_MINUTES}m/threshold_sensitivity_by_threshold.csv

Default grid size is 3^5 = 243 threshold combinations per dataset.
EOF
