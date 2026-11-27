#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

BUNDLE_ROOT="${BUNDLE_ROOT:-archive/tabnet_remote_bundle}"
BUNDLE_DIR="$BUNDLE_ROOT/LaDe"
INCLUDE_SHORT_HORIZONS="${INCLUDE_SHORT_HORIZONS:-0}"

rm -rf "$BUNDLE_ROOT"
mkdir -p "$BUNDLE_DIR/scripts" "$BUNDLE_DIR/archive"

copy_file() {
  local src="$1"
  local dst="$BUNDLE_DIR/$src"
  if [[ ! -f "$src" ]]; then
    echo "Missing required file: $src" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$dst")"
  cp "$src" "$dst"
}

copy_file requirements.txt
copy_file requirements-tabnet.txt
copy_file scripts/train_weather_binary_hypothesis.py
copy_file scripts/run_tabnet_stability_remote.sh
copy_file scripts/run_weather_future_matrix.sh
copy_file scripts/summarize_weather_future_matrix.py
copy_file scripts/train_xgboost_weather_ablation.py
copy_file scripts/train_calendar_weather_ablation.py
copy_file scripts/build_air_quality_features.py
copy_file archive/city_weather_hourly_features.csv
copy_file archive/demand_pickup_1d_no_aoi.csv
copy_file archive/demand_delivery_1d_no_aoi.csv

if [[ "$INCLUDE_SHORT_HORIZONS" == "1" ]]; then
  copy_file archive/demand_pickup_30min_no_aoi.csv
  copy_file archive/demand_delivery_30min_no_aoi.csv
  copy_file archive/demand_pickup_1h_no_aoi.csv
  copy_file archive/demand_delivery_1h_no_aoi.csv
fi

cat > "$BUNDLE_DIR/README_REMOTE_TABNET.md" <<'EOF'
# Remote TabNet Bundle

This bundle contains only the code and data needed to run TabNet stability
experiments for the weather binary hypothesis.

## Setup

```bash
cd LaDe
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt -r requirements-tabnet.txt
```

Check GPU:

```bash
python - <<'PY'
import torch
print("cuda available:", torch.cuda.is_available())
print("device:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu")
PY
```

## Smoke Test

```bash
DATASET=pickup \
FREQ_MINUTES=1440 \
SEEDS=42 \
TABNET_MAX_EPOCHS=5 \
TABNET_PATIENCE=2 \
TABNET_DEVICE=auto \
bash scripts/run_tabnet_stability_remote.sh
```

## Full Daily Runs

```bash
DATASET=pickup \
FREQ_MINUTES=1440 \
TABNET_DEVICE=auto \
TABNET_MAX_EPOCHS=150 \
TABNET_PATIENCE=25 \
SEEDS=1,2,3,4,5,6,7,8,9,10,42,2024,3407,777,1004 \
bash scripts/run_tabnet_stability_remote.sh
```

```bash
DATASET=delivery \
FREQ_MINUTES=1440 \
TABNET_DEVICE=auto \
TABNET_MAX_EPOCHS=150 \
TABNET_PATIENCE=25 \
SEEDS=1,2,3,4,5,6,7,8,9,10,42,2024,3407,777,1004 \
bash scripts/run_tabnet_stability_remote.sh
```

## Main Comparison (TabNet as a third main model, all six tasks)

Requires `INCLUDE_SHORT_HORIZONS=1` when the bundle is prepared.

```bash
MODELS=tabnet \
SEEDS=42,7,2024 \
DATASETS=pickup,delivery \
FREQ_MINUTES_LIST=30,60,1440 \
PERMUTATION_REPEATS=0 \
GROUP_PERMUTATION_REPEATS=20 \
TABNET_MAX_EPOCHS=150 \
TABNET_PATIENCE=25 \
TABNET_BATCH_SIZE=2048 \
TABNET_VIRTUAL_BATCH_SIZE=256 \
TABNET_DEVICE=auto \
TABNET_NUM_THREADS=4 \
OUTPUT_ROOT=archive/tabnet_main_comparison_seedfix \
bash scripts/run_weather_future_matrix.sh 2>&1 | tee tabnet_main_comparison_seedfix.log
```

Reproducibility check (same seed twice must give identical MAE):

```bash
MODELS=tabnet SEEDS=42 DATASETS=pickup FREQ_MINUTES_LIST=1440 \
GROUP_PERMUTATION_REPEATS=0 TABNET_MAX_EPOCHS=150 TABNET_PATIENCE=25 \
TABNET_BATCH_SIZE=2048 TABNET_VIRTUAL_BATCH_SIZE=256 TABNET_NUM_THREADS=4 \
OUTPUT_ROOT=archive/tabnet_repro_check \
bash scripts/run_weather_future_matrix.sh
```

Send back `archive/tabnet_main_comparison_seedfix/`, `archive/tabnet_repro_check/` and `tabnet_main_comparison_seedfix.log`.

Outputs are written under:

```text
archive/weather_binary_tabnet_stability_pickup_1440m/
archive/weather_binary_tabnet_stability_delivery_1440m/
```

For long runs, use tmux:

```bash
tmux new -s lade_tabnet
```

Detach with `Ctrl-b`, then `d`. Reattach:

```bash
tmux attach -t lade_tabnet
```
EOF

chmod +x "$BUNDLE_DIR/scripts/run_tabnet_stability_remote.sh"

tar -czf "$BUNDLE_ROOT.tar.gz" -C "$BUNDLE_ROOT" LaDe

echo "Prepared remote TabNet bundle:"
du -sh "$BUNDLE_DIR" "$BUNDLE_ROOT.tar.gz"
echo
echo "Send this file to the server:"
echo "  $BUNDLE_ROOT.tar.gz"
echo
echo "On the server:"
echo "  tar -xzf tabnet_remote_bundle.tar.gz"
echo "  cd LaDe"
