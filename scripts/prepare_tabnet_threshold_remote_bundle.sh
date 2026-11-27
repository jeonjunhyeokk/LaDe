#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

BUNDLE_ROOT="${BUNDLE_ROOT:-archive/tabnet_threshold_seedfixenv_remote_20261111}"
ARCHIVE_PATH="${ARCHIVE_PATH:-$BUNDLE_ROOT.tar.gz}"
if [[ -e "$BUNDLE_ROOT" || -e "$ARCHIVE_PATH" ]]; then
  echo "Bundle already exists; use a new BUNDLE_ROOT / ARCHIVE_PATH." >&2
  exit 1
fi
BUNDLE_DIR="$BUNDLE_ROOT/TabNetThreshold"
mkdir -p "$BUNDLE_DIR"
FILES=(
  scripts/run_tabnet_threshold_remote.sh
  docs/README_TABNET_THRESHOLD.md
  scripts/run_tabnet_threshold_sensitivity.py
  scripts/run_weather_threshold_sensitivity.py
  scripts/train_weather_binary_hypothesis.py
  scripts/train_xgboost_weather_ablation.py
  scripts/train_calendar_weather_ablation.py
  scripts/build_weather_features.py
  scripts/build_air_quality_features.py
  tests/test_tabnet_threshold_sensitivity.py
  archive/city_weather_hourly_raw.csv
  archive/demand_pickup_1d_no_aoi.csv
  archive/demand_delivery_1d_no_aoi.csv
  archive/reference_revision_20260909/threshold_summary.csv
  archive/tabnet_main_comparison_seedfix/pickup_1440m/metrics_by_run.csv
  archive/tabnet_main_comparison_seedfix/pickup_1440m/RUN_CONFIG.json
  archive/tabnet_main_comparison_seedfix/delivery_1440m/metrics_by_run.csv
  archive/tabnet_main_comparison_seedfix/delivery_1440m/RUN_CONFIG.json
)
for src in "${FILES[@]}"; do
  mkdir -p "$BUNDLE_DIR/$(dirname "$src")"
  cp "$src" "$BUNDLE_DIR/$src"
done
cp docs/README_TABNET_THRESHOLD.md "$BUNDLE_DIR/README_TABNET_THRESHOLD.md"
chmod +x "$BUNDLE_DIR/scripts/run_tabnet_threshold_remote.sh"
FILES+=(README_TABNET_THRESHOLD.md)
printf '%s\n' "${FILES[@]}" | sort > "$BUNDLE_DIR/BUNDLE_MANIFEST.txt"
(
  cd "$BUNDLE_DIR"
  while IFS= read -r file; do
    shasum -a 256 "$file"
  done < BUNDLE_MANIFEST.txt > BUNDLE_SHA256SUMS.txt
)
COPYFILE_DISABLE=1 tar -czf "$ARCHIVE_PATH" -C "$BUNDLE_ROOT" TabNetThreshold
shasum -a 256 "$ARCHIVE_PATH" > "$ARCHIVE_PATH.sha256"
du -h "$ARCHIVE_PATH"
