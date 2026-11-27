# Experiment Summary

## 1. Pickup 30-Minute Baseline: Feature Set Comparison

| Setting | MAE | RMSE | Train Rows | Test Rows | Notes |
|---|---:|---:|---:|---:|---|
| `lag_only` | 1.3381 | 2.6543 | 754,637 | 170,522 | Lag features only |
| `rolling_only` | 1.5200 | 2.9927 | 786,227 | 177,407 | Rolling mean only |
| `lag_rolling` | 1.3154 | 2.6037 | 754,637 | 170,522 | Best among the three |

Interpretation:
- Lag features were more useful than rolling-only features.
- Combining lag and rolling features gave the best overall performance.
- This suggests that short-term fluctuations and smoothed trend information are complementary.

## 2. Pickup 10-Minute Baseline: Lag Horizon / Weekly Mean Comparison

| Setting | Lag Windows | Rolling Mean | MAE | RMSE | Train Rows | Test Rows |
|---|---|---|---:|---:|---:|---:|
| `lagonly_10_30_60` | 10m, 30m, 60m | None | 0.6546 | 1.2894 | 2,358,280 | 531,974 |
| `lagonly_10_30_60_1d` | 10m, 30m, 60m, 1d | None | 0.6212 | 1.2302 | 2,345,185 | 529,274 |
| `lagonly_10_30_60_1d_7d` | 10m, 30m, 60m, 1d, 7d | None | 0.6241 | 1.2268 | 2,263,510 | 511,724 |
| `lagonly_10_30_60_1d_7d_plus_roll7d` | 10m, 30m, 60m, 1d, 7d | 7d mean | 0.6186 | 1.2150 | 2,263,510 | 511,724 |

Interpretation:
- Adding the 1-day lag clearly improved performance over short lags alone.
- Adding the 7-day lag alone produced only marginal improvement.
- Adding the 7-day rolling mean produced the best result in this comparison.
- Weekly seasonality appears to be captured more effectively by a smoothed weekly statistic than by a single weekly lag alone.

Caution:
- Experiments using a 7-day lag have fewer usable rows because they require a longer history.
- For a perfectly controlled comparison, the same evaluation window should be enforced across all settings.

## 3. City-Level 5D Delivery Vector Forecasting

Target vector order:
- `[Chongqing, Hangzhou, Jilin, Shanghai, Yantai]`

Overall vector metrics:
- Vector MAE: `28.0945`
- Vector RMSE: `68.9346`

City-level results:

| City | MAE | RMSE | Mean Actual | Mean Pred |
|---|---:|---:|---:|---:|
| Chongqing | 58.5268 | 111.5113 | 198.1463 | 147.2056 |
| Hangzhou | 42.1988 | 79.7947 | 243.1716 | 233.2081 |
| Jilin | 1.2260 | 2.1927 | 0.2629 | 1.4432 |
| Shanghai | 34.7369 | 70.0464 | 231.0289 | 216.4899 |
| Yantai | 3.7841 | 6.8292 | 22.5808 | 22.2787 |

Interpretation:
- The city-vector model is useful for comparing relative rider demand across the five cities.
- Errors are largest in the high-demand cities (Chongqing, Hangzhou, Shanghai).
- Smaller-demand cities (Jilin, Yantai) are easier to predict in absolute terms.

## 4. Weather-Aware Data-Centric Forecasting

Research direction:
- The main question is whether weather-derived data representations improve
  demand forecasting.
- XGBoost, histogram gradient boosting, random forest, and naive lag baselines
  are evaluators, not the research contribution.
- Claims should prioritize within-model comparisons: no weather vs. weather
  groups under the same split.

Pickup 1-week model comparison:

| Model | Best Weather Setting | MAE | RMSE | WAPE | sMAPE |
|---|---|---:|---:|---:|---:|
| `hist_gradient_boosting` | `binary` | 321.4479 | 503.8660 | 17.1901 | 19.4871 |
| `random_forest` | `binary` | 330.3334 | 525.2621 | 17.6653 | 19.2485 |
| `xgboost` | `binary` | 360.6756 | 539.9003 | 19.2879 | 20.7979 |
| `naive_previous_slot` | none | 336.0704 | 538.4911 | 17.9721 | 18.5777 |
| `naive_previous_week` | none | 336.0704 | 538.4911 | 17.9721 | 18.5777 |

Interpretation:
- The best weather group is consistently `binary` for all three learned models.
- Binary weather indicators are more useful than raw, lagged, rolling, or all
  weather features in this first controlled comparison.
- The naive weekly baseline remains competitive, so weather-aware gains should
  be reported against both no-weather learned models and naive lag baselines.
- `WAPE` and `sMAPE` are now included to reduce reliance on unstable MAPE in
  sparse demand buckets.

## 5. Takeaways So Far

- `pickup + 30min + no_aoi + lag_rolling` is the current best simple baseline at the region level.
- For finer 10-minute forecasting, `1-day lag` is clearly helpful.
- `7-day rolling mean` is more helpful than `7-day lag` alone.
- For weather-aware forecasting, `binary` weather indicators are the strongest
  first-round weather representation on pickup 1-week demand.
- The city-level vector formulation is suitable for rider allocation analysis because it predicts demand across all five cities at each timestamp.
