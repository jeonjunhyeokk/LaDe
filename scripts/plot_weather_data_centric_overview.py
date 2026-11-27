from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ARCHIVE = Path("archive")
INPUT = ARCHIVE / "weather_data_centric_interval_overview.csv"


def interval_order(value: str) -> int:
    order = {"30min": 0, "1h": 1, "1d": 2, "1w": 3}
    return order.get(value, 99)


def save_weather_improvement(df: pd.DataFrame) -> None:
    plot_df = df.copy()
    plot_df["interval_order"] = plot_df["interval"].map(interval_order)
    plot_df = plot_df.sort_values(["interval_order", "model"])

    labels = [f"{row.interval}\n{row.model.replace('hist_gradient_boosting', 'HGB')}" for row in plot_df.itertuples()]
    colors = ["#2f7d62" if value > 0 else "#9f4f4f" for value in plot_df["mae_improve_pct"]]

    fig, ax = plt.subplots(figsize=(11, 5.5))
    ax.bar(labels, plot_df["mae_improve_pct"], color=colors)
    ax.axhline(0, color="#333333", linewidth=1)
    ax.set_ylabel("MAE improvement from weather (%)")
    ax.set_title("Weather Feature Benefit by Forecasting Interval")
    ax.tick_params(axis="x", labelrotation=0)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(ARCHIVE / "weather_interval_mae_improvement.png", dpi=180)
    plt.close(fig)


def save_baseline_best_naive(df: pd.DataFrame) -> None:
    plot_df = df[df["model"] == "hist_gradient_boosting"].copy()
    plot_df["interval_order"] = plot_df["interval"].map(interval_order)
    plot_df = plot_df.sort_values("interval_order")

    x = range(len(plot_df))
    width = 0.25

    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.bar([i - width for i in x], plot_df["baseline_wape"], width=width, label="No weather", color="#6b7280")
    ax.bar([i for i in x], plot_df["best_weather_wape"], width=width, label="Best weather", color="#2f7d62")
    ax.bar([i + width for i in x], plot_df["best_naive_wape"], width=width, label="Best naive", color="#b7791f")
    ax.set_xticks(list(x))
    ax.set_xticklabels(plot_df["interval"])
    ax.set_ylabel("WAPE (%)")
    ax.set_title("No-Weather vs Best-Weather vs Naive Baselines (HGB)")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(ARCHIVE / "weather_interval_wape_comparison.png", dpi=180)
    plt.close(fig)


def save_best_combo_table(df: pd.DataFrame) -> None:
    table_df = df[
        [
            "interval",
            "model",
            "best_weather_combo",
            "mae_improve_pct",
            "wape_improve_pct",
            "best_weather_vs_naive_mae_pct",
        ]
    ].copy()
    table_df["model"] = table_df["model"].replace({"hist_gradient_boosting": "HGB"})
    table_df = table_df.sort_values(["interval"], key=lambda s: s.map(interval_order))
    table_df.to_csv(ARCHIVE / "weather_visual_summary_table.csv", index=False)


def main() -> None:
    df = pd.read_csv(INPUT)
    save_weather_improvement(df)
    save_baseline_best_naive(df)
    save_best_combo_table(df)
    print("Wrote:")
    print(ARCHIVE / "weather_interval_mae_improvement.png")
    print(ARCHIVE / "weather_interval_wape_comparison.png")
    print(ARCHIVE / "weather_visual_summary_table.csv")


if __name__ == "__main__":
    main()
