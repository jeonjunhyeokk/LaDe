from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


KEEP_FILES = {
    ".gitkeep",
    "README.md",
    "schema_summary.json",
    "demand_table_inventory.csv",
    "demand_pickup_10min_no_aoi.csv",
    "demand_pickup_30min_no_aoi.csv",
    "demand_pickup_1h_no_aoi.csv",
    "demand_pickup_1d_no_aoi.csv",
    "demand_pickup_1w_no_aoi.csv",
    "demand_delivery_30min_no_aoi.csv",
    "demand_delivery_1h_no_aoi.csv",
    "demand_delivery_1d_no_aoi.csv",
    "demand_delivery_1w_no_aoi.csv",
    "city_centroids.csv",
    "city_weather_hourly_raw.csv",
    "city_weather_hourly_features.csv",
    "baseline_xgboost_summary.csv",
    "weather_ablation_overview.csv",
    "weather_ablation_detail_summary.csv",
    "weather_ablation_best_summary.csv",
    "weather_data_centric_interval_overview.csv",
    "weather_ablation_notes.md",
    "experiment_summary.md",
    "presentation_notes_mape.md",
    "experiment_summary_visualization.html",
    "figure_10min_lag_comparison.png",
    "figure_30min_feature_comparison.png",
    "figure_city_vector_comparison.png",
    "weather_ablation_baseline_vs_best.png",
    "weather_ablation_improvement.png",
    "city_vector_metrics.json",
    "city_vector_delivery_predictions.csv",
    "city_vector_rider_recommendation.csv",
}


def list_to_csv(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, list):
        return ",".join(str(item) for item in value)
    return str(value)


def write_baseline_summary(archive: Path) -> None:
    rows = []
    for path in sorted(archive.glob("xgboost_baseline_metrics*.json")):
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
        rows.append(
            {
                "original_metrics_file": path.name,
                "run_name": data.get("run_name")
                or path.stem.replace("xgboost_baseline_metrics_", "").replace(
                    "xgboost_baseline_metrics", "default"
                ),
                "freq_minutes": data.get("freq_minutes"),
                "lag_minutes": list_to_csv(data.get("lag_minutes")),
                "rolling_minutes": list_to_csv(data.get("rolling_minutes")),
                "mae": data.get("mae"),
                "rmse": data.get("rmse"),
                "train_rows": data.get("train_rows"),
                "valid_rows": data.get("valid_rows"),
                "test_rows": data.get("test_rows"),
                "feature_count": data.get("feature_count"),
            }
        )
    if rows:
        pd.DataFrame(rows).sort_values(["freq_minutes", "mae"], na_position="last").to_csv(
            archive / "baseline_xgboost_summary.csv", index=False
        )


def parse_weather_label(path: Path) -> tuple[str, str, str]:
    label = path.name.removeprefix("weather_ablation_").removesuffix("_summary.csv")
    target = "pickup"
    interval = label
    if label.startswith("delivery_"):
        target = "delivery"
        interval = label.removeprefix("delivery_")
    elif label.startswith("pickup_"):
        target = "pickup"
        interval = label.removeprefix("pickup_")
    return label, target, interval


def write_weather_summaries(archive: Path) -> None:
    frames = []
    excluded = {"weather_ablation_detail_summary.csv", "weather_ablation_best_summary.csv"}
    for path in sorted(archive.glob("weather_ablation*_summary.csv")):
        if path.name in excluded:
            continue
        df = pd.read_csv(path)
        label, target, interval = parse_weather_label(path)
        df.insert(0, "experiment", label)
        df.insert(1, "target", target)
        df.insert(2, "interval", interval)
        frames.append(df)
    if not frames:
        return
    detail = pd.concat(frames, ignore_index=True)
    detail.sort_values(["target", "interval", "mae", "rmse"]).to_csv(
        archive / "weather_ablation_detail_summary.csv", index=False
    )
    group_cols = ["target", "interval"]
    if "model" in detail.columns:
        group_cols.append("model")
    best = (
        detail.sort_values(group_cols + ["mae", "rmse"])
        .groupby(group_cols, as_index=False)
        .first()
    )
    best.to_csv(archive / "weather_ablation_best_summary.csv", index=False)


def write_demand_inventory(archive: Path) -> None:
    rows = []
    for path in sorted(archive.glob("demand_*_no_aoi.csv")):
        df = pd.read_csv(
            path,
            usecols=lambda col: col in {"datetime", "city", "region_id", "order_count"},
        )
        timestamps = pd.to_datetime(df["datetime"])
        rows.append(
            {
                "file": path.name,
                "rows": len(df),
                "start": timestamps.min(),
                "end": timestamps.max(),
                "cities": df["city"].nunique() if "city" in df else None,
                "regions": df["region_id"].nunique() if "region_id" in df else None,
                "orders": int(df["order_count"].sum()) if "order_count" in df else None,
            }
        )
    if rows:
        pd.DataFrame(rows).to_csv(archive / "demand_table_inventory.csv", index=False)


def remove_non_curated_files(archive: Path, dry_run: bool) -> list[str]:
    removed = []
    for path in sorted(archive.iterdir()):
        if path.is_file() and path.name not in KEEP_FILES:
            removed.append(path.name)
            if not dry_run:
                path.unlink()
    return removed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Merge useful LaDe archive outputs and remove noisy run artifacts."
    )
    parser.add_argument("--archive-dir", type=Path, default=Path("archive"))
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List files that would be removed without deleting them.",
    )
    args = parser.parse_args()

    archive = args.archive_dir
    write_baseline_summary(archive)
    write_weather_summaries(archive)
    write_demand_inventory(archive)
    removed = remove_non_curated_files(archive, dry_run=args.dry_run)

    action = "would remove" if args.dry_run else "removed"
    print(f"{action} {len(removed)} files")
    for name in removed:
        print(name)


if __name__ == "__main__":
    main()
