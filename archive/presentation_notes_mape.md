# Visualization Notes for Presentation

## Why MAPE is filtered
- The demand series contains many zero-demand intervals.
- In the current prediction files, the zero-demand ratio is roughly 54% in the 30-minute setting and about 60% in the 10-minute setting.
- Standard MAPE is undefined when the actual value is zero, so the charts use `MAPE (actual > 0 only)`.
- In the presentation, it is safer to say "filtered MAPE" or "MAPE on positive-demand intervals" rather than plain MAPE.

## Main talking points
### 1. 30-minute region baseline
- `lag + rolling` is the best among the three feature families.
- `rolling-only` is the weakest, which means smoothed history alone is not enough.
- `lag-only` is already strong, showing that short-term demand history is important.
- The combination performs best because it captures both immediate fluctuations and local trend.

### 2. 10-minute lag horizon experiment
- Adding the 1-day lag improves MAE, RMSE, and filtered MAPE compared with using only 10/30/60-minute lags.
- Adding the 7-day lag alone gives only a limited extra gain.
- The best result is obtained when the 7-day rolling mean is added.
- This suggests that weekly seasonality exists, but it is captured better by a smoothed weekly statistic than by a single 7-day lag point.

### 3. City vector forecasting
- The city-vector model predicts demand across the five cities at each timestamp.
- High-demand cities such as Chongqing, Hangzhou, and Shanghai dominate the absolute error.
- Smaller-demand cities are easier in absolute terms, but percentage errors can still look unstable when the base demand is very small.
- This model is useful for comparing relative rider demand across cities and supporting rider allocation decisions.

## Suggested wording
- "We report MAE and RMSE as primary error metrics and additionally report filtered MAPE on positive-demand intervals due to the large number of zero-demand buckets."
- "The 1-day lag consistently improved short-horizon forecasting, while a 7-day rolling mean was more effective than a 7-day lag alone for capturing weekly seasonality."
