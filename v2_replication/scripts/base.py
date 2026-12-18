from pathlib import Path
import os,sys
project=Path(__file__).resolve().parents[1]
root=Path(os.environ.get('REPLICATION_OUTPUT',project/'reproduced')).resolve()
for sub in ['tables','audit']: (root/sub).mkdir(exist_ok=True,parents=True)
assert sys.dont_write_bytecode
os.chdir(root)
tmp=root/'audit/.tmp'
tmp.mkdir(parents=True,exist_ok=True)
for k in ['TEMP','TMP','TMPDIR','MPLCONFIGDIR']:os.environ[k]=str(tmp)
import pandas as pd,numpy as np,pyarrow.parquet as pq, json,runpy,ast
p=project/'inputs'
extra=p/'additional'
a=p/'23_paper3c_temporal_green_justice'
b=p/'24_welfare_duration_income_funnel'
c=p/'25_paper3d_welfare_duration_justice'
master=project/'scripts/build_v2_strict_fe_master.py'
calbj=extra/'calendar.csv'
calsh=extra/'shanghai_2014_calendar_and_weather.csv'
match=a/'archive/github_replication/derived_data/beijing_matched_days.csv'
bj=b/'beijing_400d_welfare_panel.csv'
sh=b/'shanghai_90d_4seg_welfare_panel.csv'
proc=c/'data/processed'
globf=proc/'global_6country_daily_mobility_2020_2022.parquet'
countf=proc/'us_county_daily_mobility_2020_2022.parquet'
weekf=proc/'us_498city_weekly_inc_panel.parquet'
def save(df,f):df.to_csv('tables/T422_'+f+'.csv',index=False,encoding='utf-8-sig')
def dump(f,o):Path(f).write_text(json.dumps(o,ensure_ascii=False,indent=2,default=lambda x:x.item(),allow_nan=False),'utf8')
