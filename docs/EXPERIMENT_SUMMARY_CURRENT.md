# Current Experiment Summary

## 1. Research Questions

이번 실험은 기존 pickup daily binary-weather insight를 확장하고 검증하기 위해
다음 질문을 다뤘다.

1. Pickup에서 얻은 binary weather insight가 delivery dataset에도 재현되는가?
2. 30분/1시간 horizon에서도 binary weather 효과가 유지되는가?
3. `is_hot`, `is_humid` 등 binary threshold는 민감한가, 아니면 nearby threshold에서도 안정적인가?
4. TabNet 결과는 seed를 늘렸을 때 안정적인가?
5. 최종 보고서에서 성능 비교, TabNet feature selection, permutation/group evidence를 어떻게 함께 제시할 것인가?

## 2. Main Experiment Families

| Experiment | Dataset | Horizon | Models | Main output |
| --- | --- | --- | --- | --- |
| Binary-weather matrix | pickup, delivery | 30min, 1h, 1d | XGBoost, HGB | `archive/weather_binary_future_matrix_fast/overview.csv` |
| Threshold sensitivity | pickup, delivery | 1d | XGBoost, HGB | `archive/weather_threshold_sensitivity_*_1d_fast/threshold_sensitivity_overview.csv` |
| 1-day importance evidence | pickup, delivery | 1d | XGBoost, HGB | `archive/weather_binary_importance_*_1d_nontabnet/` |
| TabNet stability | pickup | 1d | TabNet | `archive/weather_binary_tabnet_stability_pickup_1440m/` |

Random Forest는 30분 horizon에서 로컬 실행 시간이 과도해 full matrix에서는 제외했다.
최종 보고서에서는 XGBoost/HGB를 primary non-TabNet evidence로 사용한다.

## 3. Binary Weather Matrix Results

Negative `binary_minus_raw_mae` means binary weather outperformed raw numeric weather.

| Dataset | Horizon | Binary over raw rate | Binary over baseline rate | Mean binary minus raw MAE | Mean binary minus baseline MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| delivery | 30 min | 100% | 50% | -0.001182 | -0.000145 |
| delivery | 60 min | 100% | 50% | -0.004038 | 0.000443 |
| delivery | 1 day | 50% | 0% | 0.121482 | 0.231999 |
| pickup | 30 min | 100% | 0% | -0.000276 | 0.002130 |
| pickup | 60 min | 0% | 0% | 0.011193 | 0.006485 |
| pickup | 1 day | 100% | 50% | -0.817113 | -0.089083 |

### Interpretation

- Pickup 1-day is the strongest setting for the binary-weather claim.
- Delivery short horizons show binary-over-raw gains, but the absolute gains are very small.
- Delivery 1-day is model-dependent: XGBoost supports binary over raw, HGB does not.
- Pickup 1-hour does not support binary over raw.
- Therefore binary weather should not be framed as universally beneficial across dataset and horizon.

Recommended wording:

> Binary weather is most robust for pickup daily demand. It partially transfers to delivery short horizons with small gains, but delivery daily and pickup 1-hour results are not consistently supportive.

## 4. Threshold Sensitivity

Baseline binary rules:

| Feature | Rule | Baseline threshold |
| --- | --- | ---: |
| `is_rainy` | `precip > 0` | positive precipitation |
| `is_heavy_rain` | `precip >= heavy_rain_mm` | 5 mm |
| `is_hot` | `temp > hot_c` | 30 C |
| `is_humid` | `humidity >= humid_pct` | 80% |
| `is_windy` | `wind >= windy_kmh` | 20 km/h |
| `is_cloudy` | `cloudcover >= cloudy_pct` | 80% |

One-factor-at-a-time sensitivity grid:

- `heavy_rain_mm`: 3, 5, 8
- `hot_c`: 28, 30, 32
- `humid_pct`: 75, 80, 85
- `windy_kmh`: 15, 20, 25
- `cloudy_pct`: 70, 80, 90

Pickup 1-day:

| Model | Runs | Binary over raw rate | Mean delta MAE | Best delta MAE | Worst delta MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| HGB | 11 | 100% | -0.354334 | -0.589096 | -0.196568 |
| XGBoost | 11 | 100% | -1.384175 | -1.622474 | -1.063663 |

Delivery 1-day:

| Model | Runs | Binary over raw rate | Mean delta MAE | Best delta MAE | Worst delta MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| HGB | 11 | 0% | 0.524773 | 0.007159 | 0.837993 |
| XGBoost | 11 | 100% | -0.575264 | -1.050212 | -0.311979 |

### Interpretation

- Pickup 1-day threshold robustness is strong: both models support binary over raw for all tested thresholds.
- Delivery 1-day is model-dependent: XGBoost supports binary thresholds, HGB does not.
- The 0/1 thresholds are defensible as an operational predictive encoding for pickup daily demand.
- They should not be described as causal or universal boundaries.

Recommended wording:

> Threshold sensitivity supports the binary encoding for pickup daily demand, but the same thresholds do not generalize uniformly to delivery daily demand.

## 5. Non-TabNet Importance Evidence

Permutation/group evidence was run only for 1-day horizon to avoid short-horizon compute explosion.

### Pickup 1-day

| Model | Strongest groups | Weather groups |
| --- | --- | --- |
| XGBoost | history 197.95, categorical ID 2.50, calendar 1.51 | binary weather 0.204, raw numeric weather -0.168 |
| HGB | history 198.23, calendar 1.14, categorical ID 0.71 | binary weather -0.025, raw numeric weather -0.378 |

### Delivery 1-day

| Model | Strongest groups | Weather groups |
| --- | --- | --- |
| XGBoost | history 92.65, categorical ID 0.39, calendar 0.22 | binary weather -0.273, raw numeric weather -0.694 |
| HGB | history 97.31, categorical ID 0.34 | binary weather -0.110, raw numeric weather -0.496 |

### Interpretation

- History dominates prediction in both pickup and delivery.
- Weather variables are small corrective signals, not primary drivers.
- Pickup XGBoost gives the clearest positive group-level evidence for binary weather.
- Delivery group permutation does not strongly support weather variables, even when performance deltas sometimes favor binary.

Recommended wording:

> Weather representation affects performance, but group permutation shows that demand history remains the dominant predictor. Weather should be presented as incremental predictive signal.

## 6. TabNet Stability Result

TabNet was run externally for pickup 1-day with 15 seeds:

`1,2,3,4,5,6,7,8,9,10,42,2024,3407,777,1004`

Each seed ran four representations:

- `none`
- `raw_numeric`
- `binary`
- `raw_plus_binary`

Total TabNet fits:

`15 seeds x 4 representations = 60 fits`

### Average performance

| Representation | MAE mean | MAE std | WAPE mean | R2 mean |
| --- | ---: | ---: | ---: | ---: |
| binary | 29.769572 | 2.429180 | 10.742977 | 0.948864 |
| none | 30.261604 | 2.679014 | 10.920536 | 0.945731 |
| raw_numeric | 30.621592 | 2.598823 | 11.050446 | 0.945506 |
| raw_plus_binary | 30.175383 | 2.385433 | 10.889422 | 0.946799 |

Average comparison:

| Comparison | Mean delta MAE | Median delta MAE | Negative rate |
| --- | ---: | ---: | ---: |
| binary - raw | -0.852019 | -0.592347 | 60.0% |
| binary - none | -0.492031 | 0.184379 | 46.7% |
| raw_plus_binary - binary | 0.405811 | -0.326432 | 53.3% |

### Best representation by seed

| Best representation | Seed count |
| --- | ---: |
| none | 5 |
| raw_plus_binary | 5 |
| binary | 3 |
| raw_numeric | 2 |

### TabNet feature selection

Group importance:

| Group | Importance mean |
| --- | ---: |
| categorical ID | 0.492427 |
| history | 0.437941 |
| calendar | 0.040023 |
| binary weather | 0.018683 |
| raw numeric weather | 0.010926 |

Top selected features:

| Feature | Group | Mean importance |
| --- | --- | ---: |
| `region_id` | categorical ID | 0.460280 |
| `lag_1440m` | history | 0.349646 |
| `lag_10080m` | history | 0.088295 |
| `city` | categorical ID | 0.030912 |
| `is_cloudy` | binary weather | 0.006944 |
| `is_rainy` | binary weather | 0.006803 |
| `cloudcover` | raw numeric weather | 0.006131 |

### Interpretation

- Average TabNet performance favors `binary`.
- Seed-level stability is limited: binary beats raw in 60% of seeds, and binary is best in only 3 of 15 seeds.
- TabNet selection gives binary weather slightly more weight than raw numeric weather.
- However, TabNet mostly relies on `region_id`, `lag_1440m`, and `lag_10080m`.
- TabNet result should be treated as supporting evidence, not the primary proof.

Recommended wording:

> TabNet average performance supports binary weather, and TabNet selection assigns higher importance to binary weather than raw weather. However, the seed-level win rate is only 60%, so TabNet provides weaker stability evidence than the tree-based pickup daily threshold results.

## 7. Consolidated Findings

### Strong findings

1. Pickup 1-day binary weather is robust against raw numeric weather.
2. Pickup 1-day threshold sensitivity strongly supports the binary encoding.
3. Weather is an incremental signal; history remains dominant.
4. TabNet average performance and selection provide auxiliary support for binary weather.

### Weaker or mixed findings

1. Delivery daily does not fully reproduce pickup daily results.
2. 30-minute and 1-hour gains are small and not uniformly stable.
3. TabNet seed stability is limited despite favorable average performance.
4. Group permutation evidence for weather is small.

## 8. Final Report Framing

Recommended final argument:

> Binary weather representation is most defensible for pickup daily demand. It is robust to threshold changes and is supported by average TabNet performance and TabNet selection, but its benefit weakens at shorter horizons and does not fully generalize to delivery demand. Weather features should be framed as incremental predictive signals on top of dominant demand-history and region effects.

Suggested report sections:

1. Problem and hypothesis
2. Dataset and horizon setup
3. Performance comparison: none vs raw vs binary vs raw+binary
4. Pickup/delivery generalization
5. Short-horizon robustness
6. Threshold sensitivity
7. TabNet stability and feature selection
8. Permutation/group evidence
9. Limitations and final conclusion

## 9. Limitations

- These are predictive experiments, not causal estimates.
- Thresholds are operational encodings, not proven behavioral cutoffs.
- Delivery results are model-dependent.
- TabNet is seed-sensitive.
- Weather group importance is small relative to history.
- Random Forest was not included in the full short-horizon matrix due local compute cost.
