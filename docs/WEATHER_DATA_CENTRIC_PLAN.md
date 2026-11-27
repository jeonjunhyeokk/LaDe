# Weather Data-Centric Experiment Plan

## Goal
Join hourly city-level weather from the Open-Meteo Historical Weather API into LaDe demand tables and test whether weather-derived variables improve demand forecasting.

This is a data-centric study. Models are used as controlled evaluators for the
same demand/weather representations, not as the main research contribution.

Official documentation used:
- https://open-meteo.com/en/docs/historical-weather-api

## Workflow
1. Fetch hourly weather for the five LaDe cities using city centroids derived from raw pickup/delivery coordinates.
2. Build weather features:
   - Raw: `temp`, `precip`, `humidity`, `wind`, `cloudcover`
   - Binary: `is_rainy`, `is_heavy_rain`, `is_hot`, `is_humid`, `is_windy`, `is_cloudy`
   - Lagged: `*_lag_1h`, `*_lag_3h`, `*_lag_24h`
   - Rolling: `*_rollmean_7d`
3. Join weather features into demand tables by `(city, floor(datetime to hour))`.
4. Run ablation comparisons on top of the current region-level baseline.

## Scripts
- `scripts/fetch_openmeteo_weather.py`
- `scripts/build_weather_features.py`
- `scripts/join_weather_to_demand.py`
- `scripts/train_xgboost_weather_ablation.py`: weather ablation, metrics, naive baselines, and model comparison

## Suggested Commands
### 1. Fetch weather
```bash
python scripts/fetch_openmeteo_weather.py \
  --demand-input archive/demand_pickup_30min_no_aoi.csv
```

### 2. Build weather features
```bash
python scripts/build_weather_features.py
```

### 3. Join weather to a demand table
```bash
python scripts/join_weather_to_demand.py \
  --demand-input archive/demand_pickup_30min_no_aoi.csv \
  --weather-input archive/city_weather_hourly_features.csv \
  --output archive/demand_pickup_30min_no_aoi_weather.csv
```

### 4. Run weather ablation
```bash
python3 scripts/train_xgboost_weather_ablation.py \
  --demand-input archive/demand_pickup_30min_no_aoi.csv \
  --weather-input archive/city_weather_hourly_features.csv \
  --freq-minutes 30 \
  --run-prefix weather_ablation_pickup_30min \
  --models xgboost,hist_gradient_boosting,random_forest \
  --include-naive-baselines
```

### 5. Run the curated first model comparison
```bash
bash scripts/run_experiment_suite.sh weather-data-centric
```

## Comparison Design
The ablation script compares:
- No weather
- One weather group at a time
- Two weather groups at a time
- All weather groups together

This matches the intended data-centric comparison:
- no weather
- one group
- two groups
- all groups

The same comparison can be evaluated with multiple models:
- `xgboost`
- `hist_gradient_boosting`
- `random_forest`

These models should be interpreted as robustness checks. The primary comparison
is still within each model: no weather vs. weather feature groups under the same
train/validation/test split.

Naive baselines can also be included:
- previous time slot
- previous day
- previous week

Naive baselines anchor the result so that weather-aware models are not only
compared against each other.

## Metrics
Report all of these metrics:
- `MAE`: absolute error in order-count units.
- `RMSE`: emphasizes large misses in high-demand buckets.
- `WAPE`: scale-stable aggregate percentage error, preferred for sparse demand.
- `sMAPE`: bounded percentage-style error that is less brittle than raw MAPE.
- `MAPE_positive`: legacy filtered MAPE on positive-demand buckets only.

For claims, prefer `MAE`, `RMSE`, and `WAPE`. Treat `MAPE_positive` as secondary
because zero-demand buckets are common.

## Controlled Evaluation
Use `--common-sample` so all weather groups are tested on the same usable rows.
For publication-quality comparisons, also pass explicit windows:

```bash
python3 scripts/train_xgboost_weather_ablation.py \
  --demand-input archive/demand_pickup_1d_no_aoi.csv \
  --weather-input archive/city_weather_hourly_features.csv \
  --freq-minutes 1440 \
  --lag-minutes 1440,10080 \
  --rolling-minutes none \
  --run-prefix weather_ablation_pickup_1d_controlled \
  --models xgboost,hist_gradient_boosting,random_forest \
  --include-naive-baselines \
  --test-start 2020-10-01 \
  --test-end 2020-10-31
```

## Notes
- Weather is hourly, so it is joined to demand using the city and the floored demand timestamp hour.
- `MAPE` should be reported carefully because many demand buckets are zero.
- With `--common-sample`, all ablations are evaluated on the same usable subset after lag/rolling history requirements are satisfied.
- Delivery weather experiments need full delivery-period weather coverage before
  they should be treated as final evidence.
