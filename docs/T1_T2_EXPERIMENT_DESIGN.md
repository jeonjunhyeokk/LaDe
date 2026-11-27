# T1/T2 Calendar and Weather Experiment Design

## Goal
Strengthen the main claim that low-cost exogenous variables improve LaDe pickup
demand forecasting, with emphasis on:

- T1: calendar features
- T2: weather features

The current evidence suggests two more specific hypotheses:

1. Binary weather indicators are more effective than raw continuous weather.
2. Weather helps longer horizons more clearly than 30-minute or 1-hour horizons.

## Experiment Ladder
Use cumulative ablation so each claim has a clean comparison point.

| Stage | Feature block | Purpose |
|---|---|---|
| T0 | demand history only | Endogenous baseline |
| T1-basic | T0 + hour/day/month/weekend | Low-risk calendar control |
| T1-official | T1-basic + China 2020 holidays/workdays/window features | Holiday-specific test |
| T2-basic-raw | T1-basic + raw weather | Tests continuous weather |
| T2-basic-binary | T1-basic + binary weather | Tests interpretable weather thresholds |
| T2-basic-all | T1-basic + raw/binary/lag/rolling weather | Tests whether more weather features help |
| T2-official-* | T1-official + weather variants | Robustness only unless stable |

Main paper tables should prioritize `T1-basic` and `T2-basic-*`. Treat
`T1-official` as a separate holiday robustness block, because the current split
shows it can be unstable.

## Why T1 Official Is Separate
In the current pickup 1-day and 1-week checks, official holiday features did not
consistently improve performance. This is plausible rather than surprising:

- LaDe pickup data spans May to October 2020, so only a few major holiday windows
  are observed.
- Holiday effects are sparse and concentrated, which can overfit under a single
  chronological split.
- Weekly buckets need interval-level holiday counts, not just the bucket start
  date. The new script uses interval-level holiday counts for this reason.

Therefore, do not claim "official holidays always improve performance" unless it
survives rolling-origin and city-level robustness checks.

## Stronger Claims To Test

### H1: Binary weather beats raw weather
Compare:

- `T2_basic_calendar_weather_raw`
- `T2_basic_calendar_weather_binary`
- `T2_basic_calendar_weather_all`

The strongest result is when binary beats raw and all-weather under the same
model, split, horizon, and common sample.

### H2: Weather effect grows with horizon
Run the same T2 comparison for:

- 30 minutes
- 1 hour
- 1 day
- 1 week

Report improvement over `T1_basic_calendar`, not only over weather-free model
variants. This supports the claim that weather is more useful for aggregated
medium/long-horizon demand than for noisy short-horizon buckets.

### H3: Pickup and delivery respond differently
The current weather experiments show pickup improves more reliably than delivery.
Keep pickup and delivery separate instead of averaging them together.

## Commands

Pickup 1-day:

```bash
python3 scripts/train_calendar_weather_ablation.py \
  --demand-input archive/demand_pickup_1d_no_aoi.csv \
  --weather-input archive/city_weather_hourly_features.csv \
  --freq-minutes 1440 \
  --lag-minutes 1440,10080 \
  --rolling-minutes none \
  --run-prefix calendar_weather_pickup_1d \
  --weather-combos raw,binary,all \
  --models hist_gradient_boosting,xgboost \
  --include-naive-baselines
```

Pickup 1-week:

```bash
python3 scripts/train_calendar_weather_ablation.py \
  --demand-input archive/demand_pickup_1w_no_aoi.csv \
  --weather-input archive/city_weather_hourly_features.csv \
  --freq-minutes 10080 \
  --lag-minutes 10080 \
  --rolling-minutes none \
  --run-prefix calendar_weather_pickup_1w \
  --weather-combos raw,binary,all \
  --models hist_gradient_boosting,xgboost \
  --include-naive-baselines
```

For short-horizon checks, use the matching demand table and frequency:

```bash
python3 scripts/train_calendar_weather_ablation.py \
  --demand-input archive/demand_pickup_30min_no_aoi.csv \
  --weather-input archive/city_weather_hourly_features.csv \
  --freq-minutes 30 \
  --lag-minutes 30,60,90,1440,10080 \
  --rolling-minutes 90,1440 \
  --run-prefix calendar_weather_pickup_30min \
  --weather-combos raw,binary,all \
  --models hist_gradient_boosting
```

## Current Sanity Check

Using `hist_gradient_boosting`:

| Task | Best T2-basic result | Interpretation |
|---|---|---|
| pickup 1-day | `basic calendar + binary weather` MAE 27.5123 | Binary weather improves over T0 and T1-basic |
| pickup 1-week | `basic calendar + binary weather` MAE 321.4479 | Stronger long-horizon improvement |

These checks support the binary-weather and long-horizon hypotheses. They also
show that official holiday features should be handled as a robustness block, not
as an assumed improvement.

## Reporting Rule
For each horizon, report:

- T0 MAE/RMSE/WAPE
- T1-basic MAE/RMSE/WAPE
- T2 raw, binary, all MAE/RMSE/WAPE
- percent improvement versus T1-basic
- same-row common-sample setting

Use MAE and WAPE as primary claims. Use RMSE to discuss spike sensitivity.
