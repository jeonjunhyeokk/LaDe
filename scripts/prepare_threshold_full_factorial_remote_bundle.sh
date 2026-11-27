#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

BUNDLE_ROOT="${BUNDLE_ROOT:-archive/weather_threshold_full_factorial_remote_bundle}"
BUNDLE_DIR="$BUNDLE_ROOT/LaDe"
ARCHIVE_PATH="${ARCHIVE_PATH:-$BUNDLE_ROOT.tar.gz}"

mkdir -p "$BUNDLE_DIR/scripts" "$BUNDLE_DIR/archive"
BUNDLE_FILES=()

copy_file() {
  local src="$1"
  local dst="$BUNDLE_DIR/$src"
  if [[ ! -f "$src" ]]; then
    echo "Missing required file: $src" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$dst")"
  cp "$src" "$dst"
  BUNDLE_FILES+=("$src")
}

copy_file requirements.txt
copy_file requirements-tabnet.txt
copy_file scripts/run_weather_threshold_sensitivity_full_factorial.sh
copy_file scripts/run_weather_threshold_sensitivity.py
copy_file scripts/train_weather_binary_hypothesis.py
copy_file scripts/train_xgboost_weather_ablation.py
copy_file scripts/train_calendar_weather_ablation.py
copy_file scripts/build_weather_features.py
copy_file scripts/build_air_quality_features.py
copy_file archive/city_weather_hourly_raw.csv
copy_file archive/demand_pickup_1d_no_aoi.csv
copy_file archive/demand_delivery_1d_no_aoi.csv

cat > "$BUNDLE_DIR/README_REMOTE_THRESHOLD_FULL_FACTORIAL.md" <<'EOF'
# Weather Binary Threshold Full-Factorial Remote Bundle

This bundle runs the additional experiment for the paper: every combination of
binary weather thresholds for pickup and delivery daily demand forecasting.

Default grid:

```text
heavy_rain_mm = 3, 5, 8
hot_c         = 28, 30, 32
humid_pct     = 75, 80, 85
windy_kmh     = 15, 20, 25
cloudy_pct    = 70, 80, 90
```

The default full-factorial size is `3^5 = 243` threshold combinations per
dataset. With the default `DATASETS=pickup,delivery`, the run covers 486
threshold settings.

## Setup

```bash
cd LaDe
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
```

Optional TabNet support:

```bash
python3 -m pip install -r requirements-tabnet.txt
```

## Smoke Test

Run one threshold combination for pickup only:

```bash
DATASETS=pickup \
MAX_RUNS=1 \
SEEDS=42 \
MODELS=hist_gradient_boosting \
SKIP_PLOTS=1 \
bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
```

## Full Paper Run

Recommended non-TabNet full run:

```bash
DATASETS=pickup,delivery \
MODELS=xgboost,hist_gradient_boosting \
SEEDS=42,7,2024 \
PERMUTATION_REPEATS=0 \
GROUP_PERMUTATION_REPEATS=0 \
SKIP_PLOTS=1 \
bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
```

Outputs are written under:

```text
archive/weather_threshold_sensitivity_full_factorial/pickup_1440m/
archive/weather_threshold_sensitivity_full_factorial/delivery_1440m/
```

Key paper tables:

```text
threshold_sensitivity_overview.csv
threshold_sensitivity_by_model.csv
threshold_sensitivity_by_threshold.csv
threshold_sensitivity_metrics_summary.csv
threshold_run_status.csv
threshold_grid.csv
```

## Resume

The launcher uses `--resume`, so completed combinations are skipped when
`metrics_summary.csv` already exists.

```bash
bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
```

## Split Across Servers

Use run-id ranges to shard the 243 combinations. Run IDs are per dataset.

Server A:

```bash
DATASETS=pickup,delivery RUN_ID_START=1 RUN_ID_END=81 \
bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
```

Server B:

```bash
DATASETS=pickup,delivery RUN_ID_START=82 RUN_ID_END=162 \
bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
```

Server C:

```bash
DATASETS=pickup,delivery RUN_ID_START=163 RUN_ID_END=243 \
bash scripts/run_weather_threshold_sensitivity_full_factorial.sh
```

After copying shard result folders back into the same output directory, rebuild
the aggregate CSVs without refitting:

```bash
python3 scripts/run_weather_threshold_sensitivity.py \
  --full-factorial \
  --only-summarize \
  --demand-input archive/demand_pickup_1d_no_aoi.csv \
  --raw-weather-input archive/city_weather_hourly_raw.csv \
  --output-root archive/weather_threshold_sensitivity_full_factorial/pickup_1440m

python3 scripts/run_weather_threshold_sensitivity.py \
  --full-factorial \
  --only-summarize \
  --demand-input archive/demand_delivery_1d_no_aoi.csv \
  --raw-weather-input archive/city_weather_hourly_raw.csv \
  --output-root archive/weather_threshold_sensitivity_full_factorial/delivery_1440m
```

## Useful Overrides

```bash
GRID='heavy_rain_mm=3,5,8;hot_c=28,30,32;humid_pct=75,80,85;windy_kmh=15,20,25;cloudy_pct=70,80,90'
OUTPUT_ROOT=archive/weather_threshold_sensitivity_full_factorial
PYTHON_BIN=python3
LOKY_MAX_CPU_COUNT=16
```
EOF
BUNDLE_FILES+=("README_REMOTE_THRESHOLD_FULL_FACTORIAL.md")

chmod +x "$BUNDLE_DIR/scripts/run_weather_threshold_sensitivity_full_factorial.sh"

printf "%s\n" "${BUNDLE_FILES[@]}" | sort > "$BUNDLE_DIR/BUNDLE_MANIFEST.txt"
BUNDLE_FILES+=("BUNDLE_MANIFEST.txt")
(
  cd "$BUNDLE_DIR"
  while IFS= read -r file; do
    shasum -a 256 "$file"
  done < BUNDLE_MANIFEST.txt > BUNDLE_SHA256SUMS.txt
)
BUNDLE_FILES+=("BUNDLE_SHA256SUMS.txt")

TAR_INCLUDE_FILE="${TMPDIR:-/tmp}/lade_threshold_bundle_files.$$"
printf "LaDe/%s\n" "${BUNDLE_FILES[@]}" | sort > "$TAR_INCLUDE_FILE"
tar -czf "$ARCHIVE_PATH" -C "$BUNDLE_ROOT" -T "$TAR_INCLUDE_FILE"

echo "Prepared threshold full-factorial remote bundle:"
du -sh "$BUNDLE_DIR" "$ARCHIVE_PATH"
echo
echo "Send this file to the server:"
echo "  $ARCHIVE_PATH"
echo
echo "On the server:"
echo "  tar -xzf $(basename "$ARCHIVE_PATH")"
echo "  cd LaDe"
