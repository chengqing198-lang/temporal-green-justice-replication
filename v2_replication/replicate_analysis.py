"""Re-estimate from the bundled inputs into a separate directory. Run with Python -B."""
import importlib.util
import json
import os
from pathlib import Path
import sys

root=Path(__file__).resolve().parent
out=Path(os.environ.get('REPLICATION_OUTPUT',root/'reproduced')).resolve()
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
m.AUDITED=p25/'outputs/reference/plot_data'
m.FROZEN=p23/'archive/github_replication'
m.DER=m.FROZEN/'derived_data'
m.main()
reference=json.loads((root/'outputs/V2_FLAGSHIP_ECONOMETRIC_MASTER.json').read_text(encoding='utf-8'))
result=json.loads((out/'V2_FLAGSHIP_ECONOMETRIC_MASTER.json').read_text(encoding='utf-8'))
report={'models':len(result['models']),'coefficients':sum(len(v['coefficients']) for v in result['models'].values()),'exact_model_identity':reference['models']==result['models']}
(out/'comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(report)
import numpy as np
for key,x in reference['models'].items():
 y=result['models'][key]
 assert {k:v for k,v in x.items() if k!='coefficients'}=={k:v for k,v in y.items() if k!='coefficients'}
 for t,r in x['coefficients'].items():
  for j,b in r.items():np.testing.assert_allclose(y['coefficients'][t][j],b,rtol=1e-10,atol=1e-11)
report['numerical_match']=True
(out/'comparison.json').write_text(json.dumps(report,indent=2))


import subprocess
for script in ['institutions','events','bootstrap','support','sensitivity','windows','direct_check','figure6','verify_figure_data']:
 subprocess.run([sys.executable,'-B',root/'scripts'/(script+'.py')],check=True)
