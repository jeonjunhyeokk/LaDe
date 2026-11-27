#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
export MPLBACKEND="${MPLBACKEND:-Agg}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/matplotlib}"
export LOKY_MAX_CPU_COUNT="${LOKY_MAX_CPU_COUNT:-8}"

DATASETS="${DATASETS:-pickup,delivery}"
FREQ_MINUTES_LIST="${FREQ_MINUTES_LIST:-30,60,1440}"
MODELS="${MODELS:-xgboost,random_forest,hist_gradient_boosting}"
SEEDS="${SEEDS:-42,7,2024}"
PERMUTATION_REPEATS="${PERMUTATION_REPEATS:-5}"
GROUP_PERMUTATION_REPEATS="${GROUP_PERMUTATION_REPEATS:-10}"
WEATHER_INPUT="${WEATHER_INPUT:-archive/city_weather_hourly_features.csv}"
OUTPUT_ROOT="${OUTPUT_ROOT:-archive/weather_binary_future_matrix}"

lag_minutes_for_freq() {
  case "$1" in
    30) echo "30,60,90,1440,10080" ;;
    60) echo "60,120,180,1440,10080" ;;
    1440) echo "1440,10080" ;;
    *) echo "$1,1440,10080" ;;
  esac
}

rolling_minutes_for_freq() {
  case "$1" in
    30) echo "90,1440" ;;
    60) echo "180,1440" ;;
    1440) echo "none" ;;
    *) echo "none" ;;
  esac
}

IFS=',' read -r -a DATASET_ARRAY <<< "$DATASETS"
IFS=',' read -r -a FREQ_ARRAY <<< "$FREQ_MINUTES_LIST"

for dataset in "${DATASET_ARRAY[@]}"; do
  dataset="$(echo "$dataset" | xargs)"
  for freq_minutes in "${FREQ_ARRAY[@]}"; do
    freq_minutes="$(echo "$freq_minutes" | xargs)"
    case "$freq_minutes" in
      30) demand_input="archive/demand_${dataset}_30min_no_aoi.csv" ;;
      60) demand_input="archive/demand_${dataset}_1h_no_aoi.csv" ;;
      1440) demand_input="archive/demand_${dataset}_1d_no_aoi.csv" ;;
      *) demand_input="archive/demand_${dataset}_${freq_minutes}min_no_aoi.csv" ;;
    esac

    if [[ ! -f "$demand_input" ]]; then
      echo "Skipping missing demand table: $demand_input" >&2
      continue
    fi

    output_dir="${OUTPUT_ROOT}/${dataset}_${freq_minutes}m"
    echo "Running dataset=${dataset} freq_minutes=${freq_minutes} output=${output_dir}"
    "$PYTHON_BIN" scripts/train_weather_binary_hypothesis.py \
      --demand-input "$demand_input" \
      --weather-input "$WEATHER_INPUT" \
      --output-dir "$output_dir" \
      --freq-minutes "$freq_minutes" \
      --lag-minutes "$(lag_minutes_for_freq "$freq_minutes")" \
      --rolling-minutes "$(rolling_minutes_for_freq "$freq_minutes")" \
      --calendar-level official \
      --models "$MODELS" \
      --seeds "$SEEDS" \
      --permutation-repeats "$PERMUTATION_REPEATS" \
      --group-permutation-repeats "$GROUP_PERMUTATION_REPEATS" \
      --tabnet-max-epochs "${TABNET_MAX_EPOCHS:-80}" \
      --tabnet-patience "${TABNET_PATIENCE:-12}" \
      --tabnet-batch-size "${TABNET_BATCH_SIZE:-1024}" \
      --tabnet-virtual-batch-size "${TABNET_VIRTUAL_BATCH_SIZE:-128}" \
      --tabnet-device "${TABNET_DEVICE:-auto}"
  done
done

"$PYTHON_BIN" scripts/summarize_weather_future_matrix.py \
  --input-root "$OUTPUT_ROOT" \
  --output "$OUTPUT_ROOT/overview.csv"

echo "Wrote future matrix overview: $OUTPUT_ROOT/overview.csv"
