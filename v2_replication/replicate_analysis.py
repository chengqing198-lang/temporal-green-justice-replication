"""Re-estimate from the bundled inputs into a separate directory. Run with Python -B."""
import importlib.util
import json
import os
from pathlib import Path
import sys

root=Path(__file__).resolve().parent
out=root/'reproduced'
out.mkdir(exist_ok=True)
inputs=root/'inputs'
p23=inputs/'23_paper3c_temporal_green_justice'
p24=inputs/'24_welfare_duration_income_funnel'
p25=inputs/'25_paper3d_welfare_duration_justice'
spec=importlib.util.spec_from_file_location('study_estimator',root/'scripts/build_v2_strict_fe_master.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.ROOT=root
m.OUT=out
m.PLOT=out/'plot_data'
m.P23=p23
m.P24=p24
m.P25=p25
m.PROC=p25/'data/processed'
m.AUDITED=p25/'outputs/stage3_figures/plot_data'
m.FROZEN=p23/'stage3_nature_cities/github_replication'
m.DER=m.FROZEN/'derived_data'
m.main()
reference=json.loads((root/'outputs/V2_FLAGSHIP_ECONOMETRIC_MASTER.json').read_text(encoding='utf-8'))
result=json.loads((out/'V2_FLAGSHIP_ECONOMETRIC_MASTER.json').read_text(encoding='utf-8'))
report={'models':len(result['models']),'coefficients':sum(len(v['coefficients']) for v in result['models'].values()),'exact_model_identity':reference['models']==result['models']}
(out/'comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(report)
if not report['exact_model_identity']:raise SystemExit(1)

