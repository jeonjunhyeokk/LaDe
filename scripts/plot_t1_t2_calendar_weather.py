from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ARCHIVE = Path("archive")
SUMMARY_FILES = {
    "1d": ARCHIVE / "calendar_weather_pickup_1d_hgb_check_summary.csv",
    "1w": ARCHIVE / "calendar_weather_pickup_1w_hgb_check_summary.csv",
}
FALLBACK_SUMMARY_FILES = {
    "1d": ARCHIVE / "calendar_weather_pickup_1d_summary.csv",
    "1w": ARCHIVE / "calendar_weather_pickup_1w_summary.csv",
}
WEATHER_INTERVAL_OVERVIEW = ARCHIVE / "weather_data_centric_interval_overview.csv"

STAGE_LABELS = {
    "T0_history_only": "T0\nHistory",
    "T1_basic_calendar": "T1\nBasic cal.",
    "T1_official_calendar": "T1\nOfficial cal.",
    "T2_basic_calendar_weather_raw": "T2\nRaw weather",
    "T2_basic_calendar_weather_binary": "T2\nBinary weather",
    "T2_official_calendar_weather_binary": "T2\nOfficial+binary",
}
STAGE_ORDER = list(STAGE_LABELS)


def read_summary(interval: str) -> pd.DataFrame:
    path = SUMMARY_FILES[interval]
    if not path.exists():
        path = FALLBACK_SUMMARY_FILES[interval]
    df = pd.read_csv(path)
    df = df[df["model"] == "hist_gradient_boosting"].copy()
    df["interval"] = interval
    return df


def build_overview() -> pd.DataFrame:
    df = pd.concat([read_summary(interval) for interval in SUMMARY_FILES], ignore_index=True)
    rows = []
    for interval, group in df.groupby("interval"):
        t0 = group[group["stage"] == "T0_history_only"].iloc[0]
        t1 = group[group["stage"] == "T1_basic_calendar"].iloc[0]
        for row in group.itertuples(index=False):
            rows.append(
                {
                    "interval": interval,
                    "stage": row.stage,
                    "calendar_level": row.calendar_level,
                    "weather_combo": row.weather_combo,
                    "mae": row.mae,
                    "rmse": row.rmse,
                    "wape": row.wape,
                    "smape": row.smape,
                    "mae_improve_vs_t0_pct": (t0.mae - row.mae) / t0.mae * 100,
                    "mae_improve_vs_t1_basic_pct": (t1.mae - row.mae) / t1.mae * 100,
                    "wape_improve_vs_t1_basic_pct": (t1.wape - row.wape) / t1.wape * 100,
                    "rmse_improve_vs_t1_basic_pct": (t1.rmse - row.rmse) / t1.rmse * 100,
                    "feature_count": row.feature_count,
                    "train_rows": row.train_rows,
                    "valid_rows": row.valid_rows,
                    "test_rows": row.test_rows,
                }
            )
    overview = pd.DataFrame(rows)
    overview.to_csv(ARCHIVE / "t1_t2_calendar_weather_overview.csv", index=False)
    return overview


def plot_mae_by_stage(overview: pd.DataFrame) -> None:
    plot_df = overview[overview["stage"].isin(STAGE_ORDER)].copy()
    plot_df["stage_order"] = plot_df["stage"].map({stage: i for i, stage in enumerate(STAGE_ORDER)})
    plot_df = plot_df.sort_values(["interval", "stage_order"])

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    colors = {
        "T0_history_only": "#6b7280",
        "T1_basic_calendar": "#4f6f9f",
        "T1_official_calendar": "#7b5ea7",
        "T2_basic_calendar_weather_raw": "#b7791f",
        "T2_basic_calendar_weather_binary": "#2f7d62",
        "T2_official_calendar_weather_binary": "#9f4f4f",
    }
    for ax, interval in zip(axes, ["1d", "1w"]):
        part = plot_df[plot_df["interval"] == interval]
        ax.bar(
            [STAGE_LABELS[stage] for stage in part["stage"]],
            part["mae"],
            color=[colors[stage] for stage in part["stage"]],
        )
        ax.set_title(f"Pickup {interval}: MAE by T1/T2 Stage")
        ax.set_ylabel("MAE")
        ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(ARCHIVE / "t1_t2_pickup_mae_by_stage.png", dpi=180)
    plt.close(fig)


def plot_weather_gain_vs_t1(overview: pd.DataFrame) -> None:
    stages = [
        "T2_basic_calendar_weather_raw",
        "T2_basic_calendar_weather_binary",
    ]
    plot_df = overview[overview["stage"].isin(stages)].copy()
    label_map = {
        "T2_basic_calendar_weather_raw": "Raw weather",
        "T2_basic_calendar_weather_binary": "Binary weather",
    }
    plot_df["label"] = plot_df["stage"].map(label_map)

    fig, ax = plt.subplots(figsize=(9, 5.2))
    x = range(len(plot_df["interval"].unique()))
    width = 0.34
    for offset, stage in zip([-width / 2, width / 2], stages):
        part = plot_df[plot_df["stage"] == stage].sort_values("interval")
        ax.bar(
            [i + offset for i in x],
            part["mae_improve_vs_t1_basic_pct"],
            width=width,
            label=label_map[stage],
            color="#b7791f" if "raw" in stage else "#2f7d62",
        )
    ax.axhline(0, color="#333333", linewidth=1)
    ax.set_xticks(list(x))
    ax.set_xticklabels(["1 day", "1 week"])
    ax.set_ylabel("MAE improvement vs T1-basic (%)")
    ax.set_title("Binary Weather Gives a Larger Gain Than Raw Weather")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(ARCHIVE / "t1_t2_raw_vs_binary_weather_gain.png", dpi=180)
    plt.close(fig)


def plot_horizon_effect() -> None:
    if not WEATHER_INTERVAL_OVERVIEW.exists():
        return
    df = pd.read_csv(WEATHER_INTERVAL_OVERVIEW)
    df = df[(df["target"] == "pickup") & (df["model"] == "hist_gradient_boosting")].copy()
    order = {"30min": 0, "1h": 1, "1d": 2, "1w": 3}
    df["interval_order"] = df["interval"].map(order)
    df = df.sort_values("interval_order")

    colors = ["#9f4f4f" if value < 0 else "#2f7d62" for value in df["mae_improve_pct"]]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.bar(df["interval"], df["mae_improve_pct"], color=colors)
    ax.axhline(0, color="#333333", linewidth=1)
    ax.set_ylabel("MAE improvement from best weather (%)")
    ax.set_title("Weather Benefit Is Clearer at 1-Day and 1-Week Horizons")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(ARCHIVE / "t1_t2_weather_gain_by_horizon.png", dpi=180)
    plt.close(fig)


def write_notes(overview: pd.DataFrame) -> None:
    lines = ["# T1/T2 Calendar and Weather Results", ""]
    for interval in ["1d", "1w"]:
        group = overview[overview["interval"] == interval]
        t1 = group[group["stage"] == "T1_basic_calendar"].iloc[0]
        raw = group[group["stage"] == "T2_basic_calendar_weather_raw"].iloc[0]
        binary = group[group["stage"] == "T2_basic_calendar_weather_binary"].iloc[0]
        official_binary = group[group["stage"] == "T2_official_calendar_weather_binary"].iloc[0]
        lines.append(f"## Pickup {interval}")
        lines.append(f"- T1-basic MAE/WAPE: {t1.mae:.4f} / {t1.wape:.4f}")
        lines.append(
            f"- Raw weather improves MAE by {raw.mae_improve_vs_t1_basic_pct:.2f}% "
            f"vs T1-basic."
        )
        lines.append(
            f"- Binary weather improves MAE by {binary.mae_improve_vs_t1_basic_pct:.2f}% "
            f"vs T1-basic."
        )
        lines.append(
            f"- Official-calendar + binary changes MAE by "
            f"{official_binary.mae_improve_vs_t1_basic_pct:.2f}% vs T1-basic."
        )
        lines.append("")
    lines.extend(
        [
            "## Interpretation",
            "- Binary weather is the strongest T2 representation in both checked horizons.",
            "- The 1-week horizon shows a much larger weather gain than the 1-day horizon.",
            "- Official holiday features are unstable here and should be a robustness block.",
        ]
    )
    (ARCHIVE / "t1_t2_calendar_weather_notes.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    overview = build_overview()
    plot_mae_by_stage(overview)
    plot_weather_gain_vs_t1(overview)
    plot_horizon_effect()
    write_notes(overview)
    print("Wrote:")
    print(ARCHIVE / "t1_t2_calendar_weather_overview.csv")
    print(ARCHIVE / "t1_t2_pickup_mae_by_stage.png")
    print(ARCHIVE / "t1_t2_raw_vs_binary_weather_gain.png")
    print(ARCHIVE / "t1_t2_weather_gain_by_horizon.png")
    print(ARCHIVE / "t1_t2_calendar_weather_notes.md")


if __name__ == "__main__":
    main()
