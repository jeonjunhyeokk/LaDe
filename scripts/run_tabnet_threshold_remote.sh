#!/usr/bin/env bash
# TabNet threshold grid on the seedfix server: environment check -> tests -> smoke
# -> default thresholds (must reproduce seedfix MAE) -> full 243 x 3 grid -> results tar.
# Re-running the same command resumes; finished fits are skipped.
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON_BIN="${PYTHON_BIN:-python3}"  # same default as run_weather_future_matrix.sh (seedfix)
THREADS="${THREADS:-4}"              # seedfix: TABNET_NUM_THREADS=4
TOLERANCE="${TOLERANCE:-1e-9}"
OUT=archive/tabnet_threshold_seedfix_20261111
RUNNER=scripts/run_tabnet_threshold_sensitivity.py
export TABNET_NUM_THREADS="$THREADS" MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/matplotlib}"
mkdir -p logs

echo "== [1/6] environment ($(date '+%F %T'))"
ALLOW_ENV_MISMATCH="${ALLOW_ENV_MISMATCH:-0}" "$PYTHON_BIN" - <<'PY'
import json, os, platform, sys
import torch
seedfix = json.load(open('archive/tabnet_main_comparison_seedfix/pickup_1440m/RUN_CONFIG.json'))['environment']
print('python      ', sys.executable, platform.python_version())
print('host        ', platform.node(), '(seedfix:', seedfix['host'] + ')')
print('torch       ', torch.__version__, '(seedfix:', seedfix['torch'] + ')')
print('cuda        ', torch.cuda.is_available(), '(seedfix:', str(seedfix['cuda_available']) + ')')
print('threads     ', os.environ['TABNET_NUM_THREADS'], '(seedfix:', seedfix['tabnet_num_threads'] + ')')
problems = []
if torch.__version__ != seedfix['torch']:
    problems.append('torch version differs')
if os.environ['TABNET_NUM_THREADS'] != seedfix['tabnet_num_threads']:
    problems.append('thread count differs')
if platform.node() != seedfix['host']:
    print('WARNING: different host name; the default-threshold check below decides.')
if problems and os.environ['ALLOW_ENV_MISMATCH'] != '1':
    sys.exit('STOP: ' + ', '.join(problems) + '. Use the Python that ran seedfix (PYTHON_BIN=...).')
PY

echo "== [2/6] unit tests"
"$PYTHON_BIN" -m unittest discover -s tests -p 'test_tabnet_threshold_sensitivity.py'

echo "== [3/6] smoke (4 short fits, separate folder)"
"$PYTHON_BIN" -u "$RUNNER" --smoke --threads "$THREADS"

echo "== [4/6] default thresholds (12 fits) vs seedfix"
"$PYTHON_BIN" -u "$RUNNER" --baseline-only --threads "$THREADS"
TOLERANCE="$TOLERANCE" ALLOW_MISMATCH="${ALLOW_MISMATCH:-0}" "$PYTHON_BIN" - <<'PY'
import os, sys
import pandas as pd
df = pd.read_csv('archive/tabnet_threshold_seedfix_20261111/summary/seedfix_comparison.csv')
print(df.to_string(index=False))
worst = df.mae_difference.abs().max()
if len(df) != 12 or worst > float(os.environ['TOLERANCE']):
    msg = f'seedfix not reproduced: rows={len(df)}, max |diff|={worst:.6g}'
    if os.environ['ALLOW_MISMATCH'] != '1':
        sys.exit('STOP: ' + msg + '. Send summary/seedfix_comparison.csv and RUN_CONFIG.json before the full grid.')
    print('WARNING:', msg)
else:
    print(f'OK: all 12 fits reproduce seedfix (max |diff| = {worst:.3g})')
PY

echo "== [5/6] full grid: 243 combinations x 3 seeds x 2 targets ($(date '+%F %T'))"
"$PYTHON_BIN" -u "$RUNNER" --threads "$THREADS"
"$PYTHON_BIN" - <<'PY'
import json, sys
status = json.load(open('archive/tabnet_threshold_seedfix_20261111/summary/STATUS.json'))
print(status)
if not all(t['complete'] for t in status['targets'].values()):
    sys.exit('STOP: grid incomplete; run this script again to resume.')
PY

echo "== [6/6] packaging results ($(date '+%F %T'))"
tar -czf tabnet_threshold_results_20261111.tar.gz "$OUT" logs
echo "Done. Bring back: $(pwd)/tabnet_threshold_results_20261111.tar.gz"
