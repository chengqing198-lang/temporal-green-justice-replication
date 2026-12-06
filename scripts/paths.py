"""Local analysis paths. Raw source files are supplied by the researcher."""
import os
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'derived_data'
OUT=Path(os.environ.get('PARK_RESULTS_DIR',ROOT/'reproduced'))
OUT.mkdir(exist_ok=True)
PROC=OUT/'local_inputs'
PROC.mkdir(exist_ok=True)
RAW=Path(os.environ.get('BEIJINGPARKFLOW_DIR',ROOT/'local_raw'/'beijing'))
def dump(name,data):
    (OUT/name).write_text(json.dumps(data,indent=2),encoding='utf8')
