#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
export MPLBACKEND="${MPLBACKEND:-Agg}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-/private/tmp}"
export LOKY_MAX_CPU_COUNT="${LOKY_MAX_CPU_COUNT:-8}"
RUN_NAME="${RUN_NAME:-weather_binary_hypothesis}"
OUTPUT_DIR="${OUTPUT_DIR:-archive/${RUN_NAME}}"
DEMAND_INPUT="${DEMAND_INPUT:-archive/demand_pickup_1d_no_aoi.csv}"
WEATHER_INPUT="${WEATHER_INPUT:-archive/city_weather_hourly_features.csv}"
FREQ_MINUTES="${FREQ_MINUTES:-1440}"
LAG_MINUTES="${LAG_MINUTES:-1440,10080}"
ROLLING_MINUTES="${ROLLING_MINUTES:-none}"
CALENDAR_LEVEL="${CALENDAR_LEVEL:-official}"
MODELS="${MODELS:-xgboost,random_forest,hist_gradient_boosting}"
SEEDS="${SEEDS:-42,7,2024}"
PERMUTATION_REPEATS="${PERMUTATION_REPEATS:-5}"
GROUP_PERMUTATION_REPEATS="${GROUP_PERMUTATION_REPEATS:-10}"

"$PYTHON_BIN" scripts/train_weather_binary_hypothesis.py \
  --demand-input "$DEMAND_INPUT" \
  --weather-input "$WEATHER_INPUT" \
  --output-dir "$OUTPUT_DIR" \
  --freq-minutes "$FREQ_MINUTES" \
  --lag-minutes "$LAG_MINUTES" \
  --rolling-minutes "$ROLLING_MINUTES" \
  --calendar-level "$CALENDAR_LEVEL" \
  --models "$MODELS" \
  --seeds "$SEEDS" \
  --permutation-repeats "$PERMUTATION_REPEATS" \
  --group-permutation-repeats "$GROUP_PERMUTATION_REPEATS"

cat <<EOF
Wrote experiment archive:
  $OUTPUT_DIR

Useful files:
  $OUTPUT_DIR/DISCUSSION.md
  $OUTPUT_DIR/metrics_summary.csv
  $OUTPUT_DIR/metrics_comparison.svg
  $OUTPUT_DIR/model_feature_importance_top.svg
  $OUTPUT_DIR/permutation_feature_importance_top.svg
  $OUTPUT_DIR/group_permutation_importance.svg

To include TabNet after installing torch and pytorch-tabnet:
  MODELS=xgboost,random_forest,hist_gradient_boosting,tabnet bash $0
EOF
