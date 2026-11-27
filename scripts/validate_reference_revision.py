"""Check reported evidence and the finished manuscript against saved artifacts."""
from pathlib import Path
import json
import hashlib
import re
import zipfile
import numpy as np
import pandas as pd
from docx import Document

WORK = Path('docs/reference-revision-2026-09-09')
DATA = Path('archive/reference_revision_20260909')
result = {}
fits = [json.loads(p.read_text()) for p in (DATA/'fits').glob('*.json')]
assert len(fits) == 1524
result['completed_new_fits'] = len(fits)
grid = pd.read_csv(DATA/'threshold_grid_corrected.csv')
base = pd.read_csv(DATA/'daily_metrics_summary.csv')
assert (grid.groupby(['target','model']).size() == 243).all()
assert (grid.seed_count == 3).all()
for target in ['pickup','delivery']:
    overview = pd.read_csv(f'archive/weather_threshold_sensitivity_full_factorial/{target}_1440m/threshold_sensitivity_overview.csv')
    for _, row in overview[overview.model == 'hist_gradient_boosting'].iterrows():
        if target == 'pickup' and row.run_id == 1:
            continue
        old = pd.read_csv(Path(row.output_dir)/'metrics_by_run.csv')
        selected = old[(old.model == 'hist_gradient_boosting') & (old.weather_representation == 'binary')]
        assert len(selected) == 3 and set(selected.seed) == {42,7,2024}
    for model in ['hist_gradient_boosting','xgboost']:
        entry = grid[(grid.target == target) & (grid.model == model)
                     & (grid.heavy_rain_mm == 5) & (grid.hot_c == 30)
                     & (grid.humid_pct == 80) & (grid.windy_kmh == 20)
                     & (grid.cloudy_pct == 80)].iloc[0]
        expected = base[(base.target == target) & (base.model == model)
                        & (base.representation == 'binary')].mae_mean.iloc[0]
        assert abs(entry.binary_mae-expected) < 1e-8
result['threshold_rows_verified'] = len(grid)
result['retained_hgb_seed_membership_verified'] = True
result['default_threshold_matches_primary_binary'] = True
importance = [g for r in fits for g in r.get('group_importance',[])]
assert len(importance) == 60 and all(g['repeats'] == 20 for g in importance)
result['joint_importance_model_seeds'] = 12
result['joint_importance_perturbation_evaluations'] = 1200
splits = pd.read_csv(WORK/'split-details.csv').set_index('task')
verified = pd.read_csv(WORK/'subdaily-splits-verified.csv').set_index('task')
pd.testing.assert_frame_equal(splits.loc[verified.index,verified.columns], verified)
result['subdaily_preprocessing_splits_verified'] = True
file = Path('docs/전준혁_LADE_수정본(Reference_재실험반영).docx')
doc = Document(file)
paras = [p.text for p in doc.paragraphs]
refs = [int(re.match(r'\[(\d+)\]',p)[1]) for p in paras if re.match(r'\[(\d+)\]',p)]
assert refs == list(range(1,31))
body = '\n'.join(paras[:paras.index('7. References')])
cited = {int(n) for group in re.findall(r'\[([\d,]+)\]',body) for n in group.split(',')}
assert cited == set(refs)
assert [int(re.match(r'Table (\d+)\.',p)[1]) for p in paras if re.match(r'Table \d+\.',p)] == list(range(1,9))
assert [int(re.match(r'Fig\. (\d+)\.',p)[1]) for p in paras if re.match(r'Fig\. \d+\.',p)] == list(range(1,6))
assert len(doc.tables)==8 and len(doc.inline_shapes)==5
assert 'MASE' not in body and '{{' not in body
assert 'Validation ΔMAE' not in body
with zipfile.ZipFile(file) as z:
    assert z.testzip() is None
    assert not any('comments' in n.lower() for n in z.namelist())
format_check=json.loads((WORK/'format-preservation.json').read_text())
source=Path(format_check['source'])
assert hashlib.sha256(source.read_bytes()).hexdigest() == '3c0879249d04f1b57e509c3745666bdd5b7077670f0ba26d9754a0eabaadef92'
assert format_check['styles_byte_identical'] and format_check['section_properties_identical']
result.update(references=30,all_references_cited=True,tables=8,figures=5,source_unchanged=True)
(WORK/'validation-results.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
