# Non-TabNet Experiment Results

## Scope

TabNet을 제외하고 `xgboost`, `hist_gradient_boosting`으로 다음 실험을 실행했다.

- Pickup vs delivery binary-weather hypothesis matrix
- 30-minute, 1-hour, 1-day horizon comparison
- Pickup/delivery 1-day threshold sensitivity
- Pickup/delivery 1-day permutation and group-permutation evidence

## Output Directories

| Experiment | Output |
| --- | --- |
| Dataset/horizon matrix | `archive/weather_binary_future_matrix_fast/overview.csv` |
| Pickup threshold sensitivity | `archive/weather_threshold_sensitivity_pickup_1d_fast/threshold_sensitivity_overview.csv` |
| Delivery threshold sensitivity | `archive/weather_threshold_sensitivity_delivery_1d_fast/threshold_sensitivity_overview.csv` |
| Pickup 1-day importance | `archive/weather_binary_importance_pickup_1d_nontabnet/` |
| Delivery 1-day importance | `archive/weather_binary_importance_delivery_1d_nontabnet/` |

## Dataset And Horizon Matrix

Negative `binary_minus_raw_mae` means binary weather outperformed raw numeric
weather.

| Dataset | Horizon | Binary over raw rate | Binary over baseline rate | Mean binary minus raw MAE | Mean binary minus baseline MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| delivery | 30 min | 100% | 50% | -0.001182 | -0.000145 |
| delivery | 60 min | 100% | 50% | -0.004038 | 0.000443 |
| delivery | 1 day | 50% | 0% | 0.121482 | 0.231999 |
| pickup | 30 min | 100% | 0% | -0.000276 | 0.002130 |
| pickup | 60 min | 0% | 0% | 0.011193 | 0.006485 |
| pickup | 1 day | 100% | 50% | -0.817113 | -0.089083 |

Interpretation:

- Delivery short horizons support binary over raw numeric weather, but the gain
  is very small in absolute MAE.
- Delivery 1-day does not consistently reproduce the pickup daily insight:
  XGBoost supports binary over raw, while HGB does not.
- Pickup 30-minute supports binary over raw with tiny gains, but pickup 1-hour
  does not.
- Pickup 1-day remains the strongest setting for the binary-weather claim.

## Threshold Sensitivity

The threshold sensitivity uses one-factor-at-a-time changes around the current
rules:

- `is_heavy_rain`: 3, 5, 8 mm
- `is_hot`: 28, 30, 32 C
- `is_humid`: 75, 80, 85 percent
- `is_windy`: 15, 20, 25 km/h
- `is_cloudy`: 70, 80, 90 percent

Pickup 1-day:

| Model | Runs | Binary over raw rate | Mean delta MAE | Best delta MAE | Worst delta MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| hist_gradient_boosting | 11 | 100% | -0.354334 | -0.589096 | -0.196568 |
| xgboost | 11 | 100% | -1.384175 | -1.622474 | -1.063663 |

Delivery 1-day:

| Model | Runs | Binary over raw rate | Mean delta MAE | Best delta MAE | Worst delta MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| hist_gradient_boosting | 11 | 0% | 0.524773 | 0.007159 | 0.837993 |
| xgboost | 11 | 100% | -0.575264 | -1.050212 | -0.311979 |

Interpretation:

- Pickup 1-day binary-weather benefit is robust to nearby threshold changes for
  both non-TabNet models.
- Delivery 1-day threshold sensitivity is model-dependent: XGBoost consistently
  benefits from binary thresholds, while HGB consistently does not.
- Therefore the threshold basis should be described as a stable predictive
  encoding for pickup daily demand, not as a universal causal boundary.

## Group Permutation Evidence

Mean group permutation importance is MAE increase after shuffling that group.
Only the `raw_plus_binary` stage is used.

Pickup 1-day:

| Model | Strongest groups | Weather groups |
| --- | --- | --- |
| xgboost | history 197.95, categorical ID 2.50, calendar 1.51 | binary weather 0.204, raw numeric weather -0.168 |
| hist_gradient_boosting | history 198.23, calendar 1.14, categorical ID 0.71 | binary weather -0.025, raw numeric weather -0.378 |

Delivery 1-day:

| Model | Strongest groups | Weather groups |
| --- | --- | --- |
| xgboost | history 92.65, categorical ID 0.39, calendar 0.22 | binary weather -0.273, raw numeric weather -0.694 |
| hist_gradient_boosting | history 97.31, categorical ID 0.34 | binary weather -0.110, raw numeric weather -0.496 |

Interpretation:

- History dominates prediction in both datasets.
- Weather features provide small performance changes compared with history.
- Pickup XGBoost is the clearest case where binary weather has positive
  group-level permutation value.
- Delivery group permutation does not provide strong positive weather evidence,
  even though XGBoost's performance comparison sometimes favors binary weather.

## Report Recommendation

Use the following framing in the final report:

1. Main claim: binary weather is a robust pickup 1-day predictive representation.
2. Generalization: delivery does not fully reproduce the pickup daily result;
   short-horizon delivery has small binary-over-raw gains.
3. Horizon: the binary effect weakens at 30-minute and 1-hour horizons; the
   result is not uniformly stable across horizons.
4. Thresholds: pickup daily threshold robustness supports the 0/1 encoding as a
   defensible operational representation, not as a causal cutoff.
5. Importance: performance comparison should be primary; permutation and group
   permutation should be presented as supporting evidence because weather-group
   importance is small relative to history.
