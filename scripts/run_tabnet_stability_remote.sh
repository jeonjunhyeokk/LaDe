#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
export MPLBACKEND="${MPLBACKEND:-Agg}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/matplotlib}"
export TABNET_NUM_THREADS="${TABNET_NUM_THREADS:-4}"
TABNET_DEVICE="${TABNET_DEVICE:-auto}"

DATASET="${DATASET:-pickup}"
FREQ_MINUTES="${FREQ_MINUTES:-1440}"
DEMAND_INPUT="${DEMAND_INPUT:-archive/demand_${DATASET}_1d_no_aoi.csv}"
WEATHER_INPUT="${WEATHER_INPUT:-archive/city_weather_hourly_features.csv}"
OUTPUT_DIR="${OUTPUT_DIR:-archive/weather_binary_tabnet_stability_${DATASET}_${FREQ_MINUTES}m}"
SEEDS="${SEEDS:-1,2,3,4,5,6,7,8,9,10,42,2024,3407,777,1004}"
TABNET_MAX_EPOCHS="${TABNET_MAX_EPOCHS:-150}"
TABNET_PATIENCE="${TABNET_PATIENCE:-25}"
TABNET_BATCH_SIZE="${TABNET_BATCH_SIZE:-2048}"
TABNET_VIRTUAL_BATCH_SIZE="${TABNET_VIRTUAL_BATCH_SIZE:-256}"
PERMUTATION_REPEATS="${PERMUTATION_REPEATS:-0}"
GROUP_PERMUTATION_REPEATS="${GROUP_PERMUTATION_REPEATS:-0}"

case "$FREQ_MINUTES" in
  30)
    DEFAULT_DEMAND_INPUT="archive/demand_${DATASET}_30min_no_aoi.csv"
    LAG_MINUTES="${LAG_MINUTES:-30,60,90,1440,10080}"
    ROLLING_MINUTES="${ROLLING_MINUTES:-90,1440}"
    ;;
  60)
    DEFAULT_DEMAND_INPUT="archive/demand_${DATASET}_1h_no_aoi.csv"
    LAG_MINUTES="${LAG_MINUTES:-60,120,180,1440,10080}"
    ROLLING_MINUTES="${ROLLING_MINUTES:-180,1440}"
    ;;
  1440)
    DEFAULT_DEMAND_INPUT="archive/demand_${DATASET}_1d_no_aoi.csv"
    LAG_MINUTES="${LAG_MINUTES:-1440,10080}"
    ROLLING_MINUTES="${ROLLING_MINUTES:-none}"
    ;;
  *)
    DEFAULT_DEMAND_INPUT="$DEMAND_INPUT"
    LAG_MINUTES="${LAG_MINUTES:-${FREQ_MINUTES},1440,10080}"
    ROLLING_MINUTES="${ROLLING_MINUTES:-none}"
    ;;
esac

if [[ "${DEMAND_INPUT}" == "archive/demand_${DATASET}_1d_no_aoi.csv" && "$FREQ_MINUTES" != "1440" ]]; then
  DEMAND_INPUT="$DEFAULT_DEMAND_INPUT"
fi

mkdir -p "$OUTPUT_DIR"

cat > "$OUTPUT_DIR/REMOTE_RUN_CONTEXT.txt" <<EOF
Run this from the repository root on the external server.

Dependency setup:
  $PYTHON_BIN -m pip install -r requirements.txt -r requirements-tabnet.txt

Experiment command:
  DATASET=$DATASET FREQ_MINUTES=$FREQ_MINUTES OUTPUT_DIR=$OUTPUT_DIR bash scripts/run_tabnet_stability_remote.sh

Key environment overrides:
  SEEDS=$SEEDS
  TABNET_MAX_EPOCHS=$TABNET_MAX_EPOCHS
  TABNET_PATIENCE=$TABNET_PATIENCE
  TABNET_BATCH_SIZE=$TABNET_BATCH_SIZE
  TABNET_VIRTUAL_BATCH_SIZE=$TABNET_VIRTUAL_BATCH_SIZE
  TABNET_DEVICE=$TABNET_DEVICE
EOF

"$PYTHON_BIN" scripts/train_weather_binary_hypothesis.py \
  --demand-input "$DEMAND_INPUT" \
  --weather-input "$WEATHER_INPUT" \
  --output-dir "$OUTPUT_DIR" \
  --freq-minutes "$FREQ_MINUTES" \
  --lag-minutes "$LAG_MINUTES" \
  --rolling-minutes "$ROLLING_MINUTES" \
  --calendar-level official \
  --models tabnet \
  --seeds "$SEEDS" \
  --permutation-repeats "$PERMUTATION_REPEATS" \
  --group-permutation-repeats "$GROUP_PERMUTATION_REPEATS" \
  --tabnet-max-epochs "$TABNET_MAX_EPOCHS" \
  --tabnet-patience "$TABNET_PATIENCE" \
  --tabnet-batch-size "$TABNET_BATCH_SIZE" \
  --tabnet-virtual-batch-size "$TABNET_VIRTUAL_BATCH_SIZE" \
  --tabnet-device "$TABNET_DEVICE"

echo "Wrote TabNet stability experiment to $OUTPUT_DIR"
