from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def import_or_exit() -> tuple:
    try:
        import numpy as np
        import pandas as pd
        import xgboost as xgb
        from sklearn.metrics import mean_absolute_error, mean_squared_error
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "Missing dependency: "
            f"{exc.name}. Install `pip install -r requirements.txt` before training the baseline."
        ) from exc
    return np, pd, xgb, mean_absolute_error, mean_squared_error


def parse_minutes_list(raw: str | None):
    if raw is None:
        return None
    normalized = raw.strip().lower()
    if normalized in {"", "none", "null", "-"}:
        return []
    return [int(part.strip()) for part in raw.split(",") if part.strip()]


def minutes_to_steps(minutes: int, freq_minutes: int) -> int:
    if minutes % freq_minutes != 0:
        raise ValueError(
            f"Feature window {minutes} minutes is not divisible by the dataset frequency {freq_minutes} minutes."
        )
    return minutes // freq_minutes


def default_lag_minutes(freq_minutes: int):
    return [freq_minutes, 2 * freq_minutes, 3 * freq_minutes, 24 * 60, 7 * 24 * 60]


def default_rolling_minutes(freq_minutes: int):
    return [3 * freq_minutes, 24 * 60]


def add_time_features(
    df,
    freq_minutes: int,
    lag_minutes: list[int],
    rolling_minutes: list[int],
):
    df = df.sort_values(["city", "region_id", "aoi_id", "datetime"]).copy()
    group_cols = ["city", "region_id", "aoi_id"]

    for minutes in lag_minutes:
        lag_step = minutes_to_steps(minutes, freq_minutes)
        df[f"lag_{minutes}m"] = df.groupby(group_cols)["order_count"].shift(lag_step)

    for minutes in rolling_minutes:
        window_step = minutes_to_steps(minutes, freq_minutes)
        df[f"rolling_mean_{minutes}m"] = df.groupby(group_cols)["order_count"].transform(
            lambda series: series.shift(1).rolling(window=window_step, min_periods=1).mean()
        )

    df["hour"] = df["datetime"].dt.hour
    df["dayofweek"] = df["datetime"].dt.dayofweek
    df["day"] = df["datetime"].dt.day
    df["month"] = df["datetime"].dt.month
    df["is_weekend"] = (df["dayofweek"] >= 5).astype(int)
    return df


def expand_dense_grid(df, pd, freq: str):
    group_cols = ["city", "region_id", "aoi_id"]
    dense_frames = []
    for keys, group in df.groupby(group_cols, dropna=False):
        full_index = pd.date_range(group["datetime"].min(), group["datetime"].max(), freq=freq)
        dense = group.set_index("datetime").reindex(full_index).rename_axis("datetime").reset_index()
        dense["order_count"] = dense["order_count"].fillna(0)
        for col, value in zip(group_cols, keys):
            dense[col] = value
        dense_frames.append(dense[group_cols + ["datetime", "order_count"]])
    return pd.concat(dense_frames, ignore_index=True)


def split_by_time(df, train_ratio: float, valid_ratio: float):
    timestamps = sorted(df["datetime"].drop_duplicates())
    train_end = timestamps[int(len(timestamps) * train_ratio)]
    valid_end = timestamps[int(len(timestamps) * (train_ratio + valid_ratio))]
    train_df = df[df["datetime"] < train_end]
    valid_df = df[(df["datetime"] >= train_end) & (df["datetime"] < valid_end)]
    test_df = df[df["datetime"] >= valid_end]
    return train_df, valid_df, test_df


def make_run_name(args, lag_minutes: list[int], rolling_minutes: list[int]) -> str:
    if args.run_name:
        return args.run_name
    lag_label = "none" if not lag_minutes else "lags-" + "-".join(str(v) for v in lag_minutes)
    roll_label = "none" if not rolling_minutes else "roll-" + "-".join(str(v) for v in rolling_minutes)
    return f"{lag_label}__{roll_label}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a configurable XGBoost baseline on demand table.")
    parser.add_argument("--input", type=Path, required=True, help="Demand CSV from build_demand_table.py")
    parser.add_argument("--output-dir", type=Path, default=Path("archive"))
    parser.add_argument("--train-ratio", type=float, default=0.7)
    parser.add_argument("--valid-ratio", type=float, default=0.15)
    parser.add_argument("--freq-minutes", type=int, default=30)
    parser.add_argument("--target", default="order_count")
    parser.add_argument("--lag-minutes", default=None, help="Comma-separated lag windows in minutes, e.g. 10,30,60,1440,10080. Use none to disable.")
    parser.add_argument("--rolling-minutes", default=None, help="Comma-separated rolling mean windows in minutes, e.g. 1440,10080. Use none to disable.")
    parser.add_argument("--run-name", default="", help="Optional output suffix for this experiment.")
    args = parser.parse_args()

    np, pd, xgb, mean_absolute_error, mean_squared_error = import_or_exit()

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    lag_minutes = parse_minutes_list(args.lag_minutes)
    rolling_minutes = parse_minutes_list(args.rolling_minutes)
    if lag_minutes is None:
        lag_minutes = default_lag_minutes(args.freq_minutes)
    if rolling_minutes is None:
        rolling_minutes = default_rolling_minutes(args.freq_minutes)
    run_name = make_run_name(args, lag_minutes, rolling_minutes)

    df = pd.read_csv(args.input)
    if "aoi_id" not in df.columns:
        df["aoi_id"] = "all"
    df["datetime"] = pd.to_datetime(df["datetime"])
    freq = f"{args.freq_minutes}min"
    dense = expand_dense_grid(df, pd, freq=freq)
    feature_df = add_time_features(
        dense,
        freq_minutes=args.freq_minutes,
        lag_minutes=lag_minutes,
        rolling_minutes=rolling_minutes,
    ).dropna().reset_index(drop=True)

    train_df, valid_df, test_df = split_by_time(feature_df, args.train_ratio, args.valid_ratio)
    feature_cols = [col for col in feature_df.columns if col not in {"datetime", args.target}]

    X_train = pd.get_dummies(train_df[feature_cols], columns=["city", "region_id", "aoi_id"])
    X_valid = pd.get_dummies(valid_df[feature_cols], columns=["city", "region_id", "aoi_id"])
    X_test = pd.get_dummies(test_df[feature_cols], columns=["city", "region_id", "aoi_id"])
    X_valid = X_valid.reindex(columns=X_train.columns, fill_value=0)
    X_test = X_test.reindex(columns=X_train.columns, fill_value=0)

    model = xgb.XGBRegressor(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        objective="reg:squarederror",
        random_state=42,
    )
    model.fit(
        X_train,
        train_df[args.target],
        eval_set=[(X_valid, valid_df[args.target])],
        verbose=False,
    )

    predictions = model.predict(X_test)
    metrics = {
        "mae": float(mean_absolute_error(test_df[args.target], predictions)),
        "rmse": float(np.sqrt(mean_squared_error(test_df[args.target], predictions))),
        "train_rows": int(len(train_df)),
        "valid_rows": int(len(valid_df)),
        "test_rows": int(len(test_df)),
        "feature_count": int(X_train.shape[1]),
        "freq_minutes": args.freq_minutes,
        "lag_minutes": lag_minutes,
        "rolling_minutes": rolling_minutes,
        "run_name": run_name,
    }

    pred_frame = test_df[["city", "region_id", "aoi_id", "datetime", args.target]].copy()
    pred_frame["prediction"] = predictions
    pred_frame.to_csv(output_dir / f"xgboost_baseline_predictions_{run_name}.csv", index=False)
    with (output_dir / f"xgboost_baseline_metrics_{run_name}.json").open("w", encoding="utf-8") as handle:
        json.dump(metrics, handle, indent=2)
    model.save_model(output_dir / f"xgboost_baseline_model_{run_name}.json")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
