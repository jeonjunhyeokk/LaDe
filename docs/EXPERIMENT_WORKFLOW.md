# Experiment Workflow

## Purpose
This document organizes the LaDe experiments completed so far into rerunnable steps.

## Main Scripts
- `scripts/inspect_lade.py`: inspect raw files and save schema summary
- `scripts/build_demand_table.py`: convert raw order data into demand tables
- `scripts/train_xgboost_baseline.py`: region-level XGBoost baseline with configurable lag and rolling features
- `scripts/train_city_vector_baseline.py`: 5-city delivery demand vector forecasting
- `scripts/plot_experiment_summary.py`: save PNG summary figures
- `scripts/curate_archive.py`: merge useful archive outputs and remove noisy per-run artifacts
- `scripts/run_experiment_suite.sh`: orchestration wrapper for the completed workflow

## Recommended Entry Points
### 1. Dataset inspection
```bash
bash scripts/run_experiment_suite.sh inspect
```

### 2. Demand table generation
```bash
bash scripts/run_experiment_suite.sh build-demand
```

### 3. Region-level baselines
```bash
bash scripts/run_experiment_suite.sh region-baselines
```

### 4. City-level vector baseline
```bash
bash scripts/run_experiment_suite.sh city-vector
```

### 5. Visualization
```bash
bash scripts/run_experiment_suite.sh visualize
```

### 6. Weather-aware data-centric comparison
```bash
bash scripts/run_experiment_suite.sh weather-data-centric
```

This runs the curated weather-aware comparison with XGBoost, histogram gradient
boosting, random forest, and naive lag baselines. Treat model differences as
robustness checks; the main research question is the value of weather-derived
data representations.

### 7. Full rerun
```bash
bash scripts/run_experiment_suite.sh all
```

### 8. Curate archive outputs
```bash
bash scripts/run_experiment_suite.sh curate-archive
```

## Outputs
Outputs are written under `archive/`. After running `curate-archive`, the directory
keeps only:
- demand tables needed for reruns
- weather inputs and features
- consolidated XGBoost and weather ablation summaries
- city vector metrics, predictions, and rider recommendation tables
- PNG/HTML figures and markdown notes

Noisy per-run metric JSON files, model dumps, prediction CSVs, AOI-expanded
intermediates, and sample tables are removed after their useful information is
merged into the consolidated summaries.
