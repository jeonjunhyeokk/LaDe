from __future__ import annotations

import csv
import json
import lzma
import os
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional, Sequence, Tuple


TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


@dataclass(frozen=True)
class SourceConfig:
    name: str
    files: Sequence[Path]
    city_field: str
    region_field: str
    aoi_field: str
    order_field: str
    timestamp_field: str
    time_fields: Sequence[str]
    coordinate_fields: Sequence[str]


def detect_delimiter(path: Path) -> str:
    if path.suffix.lower() != ".csv":
        return ","
    with path.open("r", encoding="utf-8", newline="") as handle:
        sample = handle.read(4096)
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t")
        return dialect.delimiter
    except csv.Error:
        return "\t" if "\t" in sample else ","


def iter_csv_rows(path: Path) -> Iterator[Dict[str, str]]:
    delimiter = detect_delimiter(path)
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        for row in reader:
            yield row


def list_source_configs(root: Path) -> Dict[str, SourceConfig]:
    pickup_files = sorted((root / "pickup").glob("*.csv"))
    delivery_files = sorted((root / "delivery").glob("*.csv"))
    return {
        "pickup": SourceConfig(
            name="pickup",
            files=pickup_files,
            city_field="city",
            region_field="region_id",
            aoi_field="aoi_id",
            order_field="order_id",
            timestamp_field="pickup_time",
            time_fields=(
                "accept_time",
                "time_window_start",
                "time_window_end",
                "pickup_time",
                "pickup_gps_time",
                "accept_gps_time",
            ),
            coordinate_fields=("lng", "lat", "pickup_gps_lng", "pickup_gps_lat"),
        ),
        "delivery": SourceConfig(
            name="delivery",
            files=delivery_files,
            city_field="city",
            region_field="region_id",
            aoi_field="aoi_id",
            order_field="order_id",
            timestamp_field="delivery_time",
            time_fields=("accept_time", "accept_gps_time", "delivery_time", "delivery_gps_time"),
            coordinate_fields=("lng", "lat", "delivery_gps_lng", "delivery_gps_lat"),
        ),
        "pickup_five_cities": SourceConfig(
            name="pickup_five_cities",
            files=(root / "pickup_five_cities.csv",),
            city_field="from_city_name",
            region_field="from_dipan_id",
            aoi_field="aoi_id",
            order_field="order_id",
            timestamp_field="got_time",
            time_fields=(
                "accept_time",
                "book_start_time",
                "expect_got_time",
                "got_time",
                "got_gps_time",
                "accept_gps_time",
            ),
            coordinate_fields=("poi_lng", "poi_lat", "got_gps_lng", "got_gps_lat"),
        ),
        "delivery_five_cities": SourceConfig(
            name="delivery_five_cities",
            files=(root / "delivery_five_cities.csv",),
            city_field="from_city_name",
            region_field="from_dipan_id",
            aoi_field="aoi_id",
            order_field="order_id",
            timestamp_field="sign_time",
            time_fields=("receipt_time", "sign_time"),
            coordinate_fields=("poi_lng", "poi_lat", "receipt_lng", "receipt_lat", "sign_lng", "sign_lat"),
        ),
    }


def guess_trajectory_schema(path: Path) -> Dict[str, object]:
    keywords = [
        "order_id",
        "from_city_name",
        "delivery_user_id",
        "courier_id",
        "region_id",
        "accept_time",
        "book_start_time",
        "expect_got_time",
        "got_time",
        "receipt_time",
        "sign_time",
        "poi_lng",
        "poi_lat",
        "aoi_id",
        "got_gps_time",
        "got_gps_lng",
        "got_gps_lat",
        "accept_gps_time",
        "accept_gps_lng",
        "accept_gps_lat",
        "receipt_lng",
        "receipt_lat",
        "sign_lng",
        "sign_lat",
        "lat",
        "lng",
        "gps",
        "trajectory",
        "20s",
    ]
    found: List[str] = []
    keyword_bytes = {keyword: keyword.encode("utf-8") for keyword in keywords}
    tail = b""
    try:
        with lzma.open(path, "rb") as handle:
            while True:
                chunk = handle.read(1024 * 1024)
                if not chunk:
                    break
                haystack = tail + chunk
                for keyword, raw_bytes in keyword_bytes.items():
                    if keyword not in found and raw_bytes in haystack:
                        found.append(keyword)
                if len(found) == len(keywords):
                    break
                tail = haystack[-256:]
    except (OSError, EOFError, lzma.LZMAError):
        return {"path": os.path.relpath(str(path.resolve()), str(path.parent.parent.resolve())), "note": "Unable to decompress trajectory pickle for string scan."}
    note = "String-scan summary only; pandas is required for exact pickle schema inspection."
    return {
        "path": os.path.relpath(str(path.resolve()), str(path.parent.parent.resolve())),
        "inferred_fields": found,
        "note": note,
    }


def parse_lade_time(raw_value: str, year: int) -> Optional[datetime]:
    if not raw_value:
        return None
    raw_value = raw_value.strip()
    try:
        return datetime.strptime(f"{year}-{raw_value}", "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def floor_time(dt: datetime, interval_minutes: int) -> datetime:
    bucket_minutes = (dt.minute // interval_minutes) * interval_minutes
    return dt.replace(minute=bucket_minutes, second=0, microsecond=0)


def interval_to_minutes(interval: str) -> int:
    mapping = {"10min": 10, "30min": 30, "1h": 60}
    if interval not in mapping:
        raise ValueError(f"Unsupported interval: {interval}")
    return mapping[interval]


def summarize_raw_source(config: SourceConfig, year: int, max_rows_per_file: Optional[int] = None) -> Dict[str, object]:
    row_count = 0
    missing_counts: Counter[str] = Counter()
    duplicate_count = 0
    parse_failures = 0
    unique_keys = set()
    min_time: Optional[datetime] = None
    max_time: Optional[datetime] = None

    for path in config.files:
        for row_idx, row in enumerate(iter_csv_rows(path), start=1):
            if max_rows_per_file is not None and row_idx > max_rows_per_file:
                break
            row_count += 1
            for field in (config.city_field, config.region_field, config.aoi_field, config.order_field, config.timestamp_field):
                if not row.get(field):
                    missing_counts[field] += 1
            event_time = parse_lade_time(row.get(config.timestamp_field, ""), year)
            if event_time is None:
                parse_failures += 1
            else:
                min_time = event_time if min_time is None else min(min_time, event_time)
                max_time = event_time if max_time is None else max(max_time, event_time)
            dedupe_key = (
                row.get(config.order_field, ""),
                row.get(config.city_field, ""),
                row.get(config.region_field, ""),
                row.get(config.aoi_field, ""),
                row.get(config.timestamp_field, ""),
            )
            if dedupe_key in unique_keys:
                duplicate_count += 1
            else:
                unique_keys.add(dedupe_key)

    return {
        "source": config.name,
        "file_count": len(config.files),
        "rows": row_count,
        "max_rows_per_file": max_rows_per_file,
        "duplicate_rows": duplicate_count,
        "missing_counts": dict(missing_counts),
        "timestamp_parse_failures": parse_failures,
        "time_range": {
            "min": min_time.strftime(TIME_FORMAT) if min_time else None,
            "max": max_time.strftime(TIME_FORMAT) if max_time else None,
        },
    }


def build_demand_table(
    config: SourceConfig,
    year: int,
    interval: str,
    include_aoi: bool = True,
    max_rows_per_file: Optional[int] = None,
) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    interval_minutes = interval_to_minutes(interval)
    aggregate: Dict[Tuple[str, str, str, datetime], int] = defaultdict(int)
    seen_rows = set()
    missing_counts: Counter[str] = Counter()
    diagnostics = {
        "source": config.name,
        "interval": interval,
        "rows_read": 0,
        "rows_kept": 0,
        "duplicate_rows_removed": 0,
        "timestamp_parse_failures": 0,
        "missing_counts": {},
        "outlier_diagnostics": {},
    }

    for path in config.files:
        for row_idx, row in enumerate(iter_csv_rows(path), start=1):
            if max_rows_per_file is not None and row_idx > max_rows_per_file:
                break
            diagnostics["rows_read"] += 1
            city = row.get(config.city_field, "").strip()
            region_id = row.get(config.region_field, "").strip()
            aoi_id = row.get(config.aoi_field, "").strip() if include_aoi else ""
            order_id = row.get(config.order_field, "").strip()
            raw_time = row.get(config.timestamp_field, "").strip()

            for field_name, field_value in (
                ("city", city),
                ("region_id", region_id),
                ("order_id", order_id),
                ("event_time", raw_time),
            ):
                if not field_value:
                    missing_counts[field_name] += 1

            event_time = parse_lade_time(raw_time, year)
            if event_time is None or not city or not region_id or not order_id:
                diagnostics["timestamp_parse_failures"] += int(event_time is None)
                continue

            dedupe_key = (order_id, city, region_id, aoi_id, raw_time)
            if dedupe_key in seen_rows:
                diagnostics["duplicate_rows_removed"] += 1
                continue
            seen_rows.add(dedupe_key)

            bucket_dt = floor_time(event_time, interval_minutes)
            aggregate[(city, region_id, aoi_id, bucket_dt)] += 1
            diagnostics["rows_kept"] += 1

    rows = []
    counts: List[int] = []
    for (city, region_id, aoi_id, bucket_dt), count in sorted(aggregate.items()):
        record = {
            "city": city,
            "region_id": region_id,
            "datetime": bucket_dt.strftime(TIME_FORMAT),
            "order_count": count,
        }
        if include_aoi:
            record["aoi_id"] = aoi_id
        rows.append(record)
        counts.append(count)

    diagnostics["missing_counts"] = dict(missing_counts)
    diagnostics["outlier_diagnostics"] = compute_outlier_diagnostics(counts)
    diagnostics["output_rows"] = len(rows)
    diagnostics["max_rows_per_file"] = max_rows_per_file
    return rows, diagnostics


def compute_outlier_diagnostics(values: Sequence[int]) -> Dict[str, object]:
    if not values:
        return {"count": 0, "note": "No aggregated rows produced."}
    ordered = sorted(values)
    q1 = percentile(ordered, 0.25)
    q3 = percentile(ordered, 0.75)
    iqr = q3 - q1
    threshold = q3 + 1.5 * iqr
    outliers = [value for value in ordered if value > threshold]
    return {
        "count": len(values),
        "min": ordered[0],
        "q1": q1,
        "median": percentile(ordered, 0.5),
        "q3": q3,
        "max": ordered[-1],
        "iqr": iqr,
        "upper_outlier_threshold": threshold,
        "outlier_bucket_count": len(outliers),
        "outlier_bucket_share": round(len(outliers) / len(values), 6),
    }


def percentile(sorted_values: Sequence[int], q: float) -> float:
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    idx = (len(sorted_values) - 1) * q
    lower = int(idx)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = idx - lower
    return sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight


def write_csv(path: Path, rows: Sequence[Dict[str, object]], fieldnames: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, payload: Dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
