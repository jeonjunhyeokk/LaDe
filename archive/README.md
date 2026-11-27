# Curated Archive Outputs

This directory keeps only the first-round LaDe experiment artifacts that are useful
for review, reporting, and rerunning the strongest baselines.

## Start Here

- `experiment_summary.md`: Main narrative summary of the completed baseline experiments.
- `weather_ablation_notes.md`: Human-readable weather ablation interpretation.
- `baseline_xgboost_summary.csv`: Consolidated XGBoost baseline metrics.
- `weather_ablation_overview.csv`: Baseline-vs-best weather summary by target and interval.
- `weather_ablation_best_summary.csv`: Best weather setting per target, interval, and model when model-comparison runs are present.
- `weather_ablation_detail_summary.csv`: Full weather ablation table merged from per-run summaries, including metrics such as `MAE`, `RMSE`, `WAPE`, and `sMAPE`.
- `demand_table_inventory.csv`: Row counts, date ranges, city counts, and region counts for kept demand tables.

## Demand Tables Kept for Reproducibility

- `demand_pickup_10min_no_aoi.csv`
- `demand_pickup_30min_no_aoi.csv`
- `demand_pickup_1h_no_aoi.csv`
- `demand_pickup_1d_no_aoi.csv`
- `demand_pickup_1w_no_aoi.csv`
- `demand_delivery_30min_no_aoi.csv`
- `demand_delivery_1h_no_aoi.csv`
- `demand_delivery_1d_no_aoi.csv`
- `demand_delivery_1w_no_aoi.csv`

AOI-expanded tables, samples, joined weather intermediates, and diagnostics were
removed because they can be regenerated and were not part of the strongest first
round result set.

## Weather Inputs

- `city_centroids.csv`: City centroid coordinates used for weather fetches.
- `city_weather_hourly_raw.csv`: Hourly weather from Open-Meteo.
- `city_weather_hourly_features.csv`: Raw, binary, lagged, and rolling weather features.

## City Vector Outputs

- `city_vector_metrics.json`: Five-city delivery vector forecast metrics.
- `city_vector_delivery_predictions.csv`: Test predictions for the vector baseline.
- `city_vector_rider_recommendation.csv`: Rider allocation style recommendation output.

Per-city model JSON files were removed because they are reproducible training
artifacts, not review artifacts.

## Figures and Presentation Artifacts

- `figure_10min_lag_comparison.png`
- `figure_30min_feature_comparison.png`
- `figure_city_vector_comparison.png`
- `weather_ablation_baseline_vs_best.png`
- `weather_ablation_improvement.png`
- `experiment_summary_visualization.html`
- `presentation_notes_mape.md`

## Dataset Inspection

- `schema_summary.json`: Full schema inspection output for the raw LaDe files.

## Removed Categories

The cleanup merged or removed these noisy categories:

- Individual `weather_ablation_*_metrics.json` files.
- Individual `weather_ablation_*_summary.csv/json` files after merging them into
  `weather_ablation_detail_summary.csv` and `weather_ablation_best_summary.csv`.
- Individual `xgboost_baseline_metrics_*.json` files after merging them into
  `baseline_xgboost_summary.csv`.
- XGBoost model JSON files and prediction CSVs.
- AOI-expanded demand tables, sample demand tables, diagnostics, and joined
  weather demand intermediates.
- Duplicate schema sample output.
