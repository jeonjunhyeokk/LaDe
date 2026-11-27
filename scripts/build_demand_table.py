from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lade_forecasting.demand import build_demand_table, list_source_configs, write_csv, write_json


def main() -> None:
    parser = argparse.ArgumentParser(description="Build LaDe spatio-temporal demand table.")
    parser.add_argument(
        "--source",
        choices=["pickup", "delivery", "pickup_five_cities", "delivery_five_cities"],
        default="pickup",
    )
    parser.add_argument("--interval", choices=["10min", "30min", "1h"], default="30min")
    parser.add_argument("--data-root", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path, default=Path("archive"))
    parser.add_argument("--year", type=int, default=2020, help="Synthetic year for MM-DD timestamps.")
    parser.add_argument("--no-aoi", action="store_true", help="Drop AOI from aggregation key and output.")
    parser.add_argument(
        "--max-rows-per-file",
        type=int,
        default=None,
        help="Optional development cap for quick validation. Default scans full files.",
    )
    args = parser.parse_args()

    configs = list_source_configs(args.data_root.resolve())
    config = configs[args.source]
    rows, diagnostics = build_demand_table(
        config=config,
        year=args.year,
        interval=args.interval,
        include_aoi=not args.no_aoi,
        max_rows_per_file=args.max_rows_per_file,
    )

    aoi_suffix = "no_aoi" if args.no_aoi else "with_aoi"
    sample_suffix = f"_sample{args.max_rows_per_file}" if args.max_rows_per_file else ""
    demand_path = args.output_dir / f"demand_{args.source}_{args.interval}_{aoi_suffix}{sample_suffix}.csv"
    diagnostics_path = args.output_dir / f"demand_{args.source}_{args.interval}_{aoi_suffix}{sample_suffix}_diagnostics.json"

    fieldnames = ["city", "region_id"]
    if not args.no_aoi:
        fieldnames.append("aoi_id")
    fieldnames.extend(["datetime", "order_count"])

    write_csv(demand_path, rows, fieldnames=fieldnames)
    write_json(diagnostics_path, diagnostics)
    print(f"Wrote {demand_path}")
    print(f"Wrote {diagnostics_path}")


if __name__ == "__main__":
    main()
