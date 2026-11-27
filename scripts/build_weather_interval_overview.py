from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def pct_improvement(baseline: float, candidate: float) -> float:
    if pd.isna(baseline) or baseline == 0:
        return float("nan")
    return (baseline - candidate) / baseline * 100


def build_overview(detail: pd.DataFrame) -> pd.DataFrame:
    rows = []
    learned = detail[~detail["model"].str.startswith("naive_")].copy()
    naive = detail[detail["model"].str.startswith("naive_")].copy()

    for keys, group in learned.groupby(["target", "interval", "model"], dropna=False):
        target, interval, model = keys
        no_weather = group[group["combo"] == "none"].sort_values(["mae", "rmse"]).head(1)
        best_weather = group[group["combo"] != "none"].sort_values(["mae", "rmse"]).head(1)
        if no_weather.empty or best_weather.empty:
            continue
        base = no_weather.iloc[0]
        best = best_weather.iloc[0]
        row = {
            "target": target,
            "interval": interval,
            "model": model,
            "baseline_combo": base["combo"],
            "baseline_mae": base["mae"],
            "baseline_rmse": base["rmse"],
            "baseline_wape": base.get("wape"),
            "baseline_smape": base.get("smape"),
            "best_weather_combo": best["combo"],
            "best_weather_mae": best["mae"],
            "best_weather_rmse": best["rmse"],
            "best_weather_wape": best.get("wape"),
            "best_weather_smape": best.get("smape"),
            "mae_improve_pct": pct_improvement(base["mae"], best["mae"]),
            "rmse_improve_pct": pct_improvement(base["rmse"], best["rmse"]),
            "wape_improve_pct": pct_improvement(base.get("wape"), best.get("wape")),
            "smape_improve_pct": pct_improvement(base.get("smape"), best.get("smape")),
            "train_rows": best["train_rows"],
            "valid_rows": best["valid_rows"],
            "test_rows": best["test_rows"],
        }
        interval_naive = naive[(naive["target"] == target) & (naive["interval"] == interval)]
        if not interval_naive.empty:
            best_naive = interval_naive.sort_values(["mae", "rmse"]).iloc[0]
            row.update(
                {
                    "best_naive_model": best_naive["model"],
                    "best_naive_mae": best_naive["mae"],
                    "best_naive_rmse": best_naive["rmse"],
                    "best_naive_wape": best_naive.get("wape"),
                    "best_weather_vs_naive_mae_pct": pct_improvement(
                        best_naive["mae"], best["mae"]
                    ),
                    "best_weather_vs_naive_wape_pct": pct_improvement(
                        best_naive.get("wape"), best.get("wape")
                    ),
                }
            )
        rows.append(row)

    return pd.DataFrame(rows).sort_values(["target", "interval", "model"])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build an interval-level weather-aware forecasting overview."
    )
    parser.add_argument(
        "--detail-input",
        type=Path,
        default=Path("archive/weather_ablation_detail_summary.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("archive/weather_data_centric_interval_overview.csv"),
    )
    args = parser.parse_args()

    detail = pd.read_csv(args.detail_input)
    overview = build_overview(detail)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    overview.to_csv(args.output, index=False)
    print(overview.to_string(index=False))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
