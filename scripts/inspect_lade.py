from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lade_forecasting.demand import detect_delimiter, guess_trajectory_schema, iter_csv_rows, list_source_configs, summarize_raw_source, write_json


def inspect_csv(path: Path) -> dict:
    rows = []
    for idx, row in enumerate(iter_csv_rows(path)):
        rows.append(row)
        if idx >= 1:
            break
    return {
        "path": os.path.relpath(str(path.resolve()), str(ROOT.resolve())),
        "delimiter": "tab" if detect_delimiter(path) == "\t" else "comma",
        "columns": list(rows[0].keys()) if rows else [],
        "sample_rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect LaDe raw dataset schema.")
    parser.add_argument("--data-root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, default=Path("archive/schema_summary.json"))
    parser.add_argument("--year", type=int, default=2020, help="Synthetic year for MM-DD timestamps.")
    parser.add_argument(
        "--max-summary-rows-per-file",
        type=int,
        default=None,
        help="Optional development cap for raw source summaries. Default scans full files.",
    )
    args = parser.parse_args()

    root = args.data_root.resolve()
    source_configs = list_source_configs(root)

    raw_files = []
    for directory in ("pickup", "delivery"):
        for path in sorted((root / directory).glob("*.csv")):
            raw_files.append(inspect_csv(path))
    for filename in ("pickup_five_cities.csv", "delivery_five_cities.csv", "roads.csv"):
        raw_files.append(inspect_csv(root / filename))

    trajectories = []
    for path in sorted((root / "trajectory").glob("*.pkl.xz")):
        trajectories.append(guess_trajectory_schema(path))

    summary = {
        "data_root": str(root),
        "year_assumption": args.year,
        "csv_files": raw_files,
        "trajectory_files": trajectories,
        "raw_source_summaries": {
            name: summarize_raw_source(config, year=args.year, max_rows_per_file=args.max_summary_rows_per_file)
            for name, config in source_configs.items()
        },
        "file_roles": {
            "pickup": [str(path.relative_to(root)) for path in source_configs["pickup"].files],
            "delivery": [str(path.relative_to(root)) for path in source_configs["delivery"].files],
            "pickup_trajectory": ["trajectory/pickup_five_cities.pkl.xz"],
            "delivery_trajectory": ["trajectory/delivery_five_cities.pkl.xz"],
            "courier_trajectory": ["trajectory/courier_detailed_trajectory_20s.pkl.xz"],
            "road_network": ["roads.csv"],
        },
    }
    write_json(args.output, summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
