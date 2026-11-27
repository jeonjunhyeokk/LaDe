from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


CITY_ORDER = ["Chongqing", "Hangzhou", "Jilin", "Shanghai", "Yantai"]
CITY_TO_INDEX = {city: idx + 1 for idx, city in enumerate(CITY_ORDER)}


def import_or_exit() -> tuple:
    try:
        import numpy as np
        import pandas as pd
        import xgboost as xgb
        from sklearn.metrics import mean_absolute_error, mean_squared_error
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "Missing dependency: "
            f"{exc.name}. Install `pip install -r requirements.txt` before training the city-vector baseline."
        ) from exc
    return np, pd, xgb, mean_absolute_error, mean_squared_error


def aggregate_city_demand(df, pd, value_name: str):
    frame = df.copy()
    frame["datetime"] = pd.to_datetime(frame["datetime"])
    city_level = frame.groupby(["datetime", "city"], as_index=False)["order_count"].sum()
    wide = (
        city_level.pivot(index="datetime", columns="city", values="order_count")
        .reindex(columns=CITY_ORDER, fill_value=0)
        .fillna(0)
        .sort_index()
    )
    wide.columns = [f"{value_name}_{city}" for city in wide.columns]
    return wide.reset_index()


def build_feature_frame(aligned, pd, freq_minutes: int):
    df = aligned.sort_values("datetime").copy()
    daily_lag = max(1, (24 * 60) // freq_minutes)
    weekly_lag = max(1, (7 * 24 * 60) // freq_minutes)

    for city in CITY_ORDER:
        pickup_col = f"pickup_{city}"
        delivery_col = f"delivery_{city}"
        for lag in (1, 2, 3, daily_lag, weekly_lag):
            df[f"{pickup_col}_lag_{lag}"] = df[pickup_col].shift(lag)
            df[f"{delivery_col}_lag_{lag}"] = df[delivery_col].shift(lag)
        for window in (3, daily_lag):
            df[f"{pickup_col}_rolling_mean_{window}"] = df[pickup_col].shift(1).rolling(window, min_periods=1).mean()
            df[f"{delivery_col}_rolling_mean_{window}"] = df[delivery_col].shift(1).rolling(window, min_periods=1).mean()

    df["hour"] = df["datetime"].dt.hour
    df["dayofweek"] = df["datetime"].dt.dayofweek
    df["day"] = df["datetime"].dt.day
    df["month"] = df["datetime"].dt.month
    df["is_weekend"] = (df["dayofweek"] >= 5).astype(int)
    return df.dropna().reset_index(drop=True)


def split_by_time(df, train_ratio: float, valid_ratio: float):
    timestamps = sorted(df["datetime"].drop_duplicates())
    train_end = timestamps[int(len(timestamps) * train_ratio)]
    valid_end = timestamps[int(len(timestamps) * (train_ratio + valid_ratio))]
    train_df = df[df["datetime"] < train_end]
    valid_df = df[(df["datetime"] >= train_end) & (df["datetime"] < valid_end)]
    test_df = df[df["datetime"] >= valid_end]
    return train_df, valid_df, test_df


def build_rider_recommendation(prediction_frame, pd):
    pred_cols = [f"pred_{city}" for city in CITY_ORDER]
    rider_frame = prediction_frame[["datetime"] + pred_cols].copy()
    rider_frame["total_predicted_delivery"] = rider_frame[pred_cols].sum(axis=1)
    for city in CITY_ORDER:
        rider_frame[f"share_{city}"] = rider_frame[f"pred_{city}"] / rider_frame["total_predicted_delivery"].replace(0, 1)
    return rider_frame


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train a city-level 5D delivery-demand baseline using aligned pickup and delivery demand."
    )
    parser.add_argument("--pickup-input", type=Path, required=True, help="Demand CSV, e.g. archive/demand_pickup_30min_no_aoi.csv")
    parser.add_argument("--delivery-input", type=Path, required=True, help="Demand CSV, e.g. archive/demand_delivery_30min_no_aoi.csv")
    parser.add_argument("--output-dir", type=Path, default=Path("archive"))
    parser.add_argument("--train-ratio", type=float, default=0.7)
    parser.add_argument("--valid-ratio", type=float, default=0.15)
    parser.add_argument("--freq-minutes", type=int, default=30)
    args = parser.parse_args()

    np, pd, xgb, mean_absolute_error, mean_squared_error = import_or_exit()

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    pickup_df = pd.read_csv(args.pickup_input)
    delivery_df = pd.read_csv(args.delivery_input)

    pickup_city = aggregate_city_demand(pickup_df, pd=pd, value_name="pickup")
    delivery_city = aggregate_city_demand(delivery_df, pd=pd, value_name="delivery")

    aligned = pickup_city.merge(delivery_city, on="datetime", how="outer").fillna(0).sort_values("datetime")
    feature_df = build_feature_frame(aligned, pd=pd, freq_minutes=args.freq_minutes)
    train_df, valid_df, test_df = split_by_time(feature_df, args.train_ratio, args.valid_ratio)

    target_cols = [f"delivery_{city}" for city in CITY_ORDER]
    feature_cols = [col for col in feature_df.columns if col not in {"datetime", *target_cols}]

    models = {}
    prediction_frame = test_df[["datetime"]].copy()
    city_metrics = {}

    for city in CITY_ORDER:
        target_col = f"delivery_{city}"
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
            train_df[feature_cols],
            train_df[target_col],
            eval_set=[(valid_df[feature_cols], valid_df[target_col])],
            verbose=False,
        )
        preds = model.predict(test_df[feature_cols])
        preds = np.clip(preds, a_min=0, a_max=None)

        prediction_frame[f"actual_{city}"] = test_df[target_col].to_numpy()
        prediction_frame[f"pred_{city}"] = preds
        models[city] = model
        city_metrics[city] = {
            "city_index": CITY_TO_INDEX[city],
            "mae": float(mean_absolute_error(test_df[target_col], preds)),
            "rmse": float(np.sqrt(mean_squared_error(test_df[target_col], preds))),
            "mean_actual": float(test_df[target_col].mean()),
            "mean_pred": float(preds.mean()),
        }

    vector_columns = [f"pred_{city}" for city in CITY_ORDER]
    actual_columns = [f"actual_{city}" for city in CITY_ORDER]
    prediction_frame["prediction_vector"] = prediction_frame[vector_columns].apply(lambda row: row.tolist(), axis=1)
    prediction_frame["actual_vector"] = prediction_frame[actual_columns].apply(lambda row: row.tolist(), axis=1)
    rider_frame = build_rider_recommendation(prediction_frame, pd=pd)

    actual_matrix = prediction_frame[actual_columns].to_numpy()
    pred_matrix = prediction_frame[vector_columns].to_numpy()
    summary = {
        "city_order": CITY_ORDER,
        "city_to_index": CITY_TO_INDEX,
        "train_rows": int(len(train_df)),
        "valid_rows": int(len(valid_df)),
        "test_rows": int(len(test_df)),
        "feature_count": int(len(feature_cols)),
        "vector_metrics": {
            "mae": float(mean_absolute_error(actual_matrix, pred_matrix)),
            "rmse": float(np.sqrt(mean_squared_error(actual_matrix, pred_matrix))),
        },
        "city_metrics": city_metrics,
        "interpretation": "Higher predicted delivery means relatively more rider demand at that city and timestamp.",
    }

    prediction_frame.to_csv(output_dir / "city_vector_delivery_predictions.csv", index=False)
    rider_frame.to_csv(output_dir / "city_vector_rider_recommendation.csv", index=False)
    with (output_dir / "city_vector_metrics.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    for city, model in models.items():
        model.save_model(output_dir / f"city_vector_model_{city.lower()}.json")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
