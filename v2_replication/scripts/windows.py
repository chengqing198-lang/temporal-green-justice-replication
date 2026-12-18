from events import *
cal=pd.read_parquet(tmp/'cal.parquet')
day=pd.Timedelta(days=1)
rows=[]; logs=[]
def windows(cc,mode):
 t=cal[cal.country_or_city==cc].set_index('date')
 dates=t.index
 if mode=='daily':
  a0=t[t.is_rest & ((t.block_len_days>=3)|((t.block_len_days==0)&(t.rest_run_len==2)&t.is_regular_weekend))].copy()
  return pd.DataFrame(dict(cc=cc,date=a0.index,window=a0.index,duration=a0.rest_run_len.values))
 specs=[]
 centered=mode=='centered'
 shift=6 if mode=='sunday' else 0
 blocks=t[t.block_len_days.ge(2)].drop_duplicates('holiday_block_start')
 forbidden=set()
 if centered:
  for r in blocks.itertuples():
   start=r.holiday_block_start+((r.block_len_days-1)//2-3)*day
   specs.append((start,r.block_len_days if r.block_len_days!=2 else -2))
   forbidden.update(pd.date_range(start,periods=7))
 for dt in dates[dates.weekday==shift]:
  g=t.loc[dt:dt+6*day]
  if len(g)<7:continue
  if g.is_holiday.any() and not centered:
   h=g[g.is_holiday].block_len_days.max()
   specs.append((dt,h if h!=2 else -2))
  elif g.is_regular_weekend.sum()==2 and g.block_len_days.sum()==0 and not g.is_makeup_workday.any() and not forbidden.intersection(g.index):
   specs.append((dt,2))
 out=[]
 for dt,h in specs:
  for when in pd.date_range(dt,periods=7):
   out.append((cc,when,dt,h))
 return pd.DataFrame(out,columns=['cc','date','window','duration'])
def prep(label):
 if label.startswith(('OECD6','US589','US51')):
  county=label.startswith('US589')
  g=pd.read_parquet(countf if county else globf)
  eligible=g.date.ge('2020-06-01')
  if not county:eligible &= (g.date.dt.month*100+g.date.dt.day).between(104,1222)
  unit='county_fips' if county else 'region_id'
  g=g[g[unit].isin(g.loc[eligible,unit].unique()) if label.endswith('_all_dates') else eligible].copy()
  if county:
   g=g[g.county_role.isin(['core_county','suburban_county'])&g.inc_tertile.isin(['Low','Mid','High'])].copy()
   g['id']=g.county_fips;g['low']=g.inc_tertile.eq('Low');g['sub']=g.county_role.eq('suburban_county');g['weight']=g.E_TOTPOP
  else:
   if label=='US51':g=g[g.country_region_code.eq('US')].copy()
   g['id']=g.region_id;g['weight']=1;g['low']=0;g['sub']=0
  g['cc']=g.country_region_code;g['parks_pct']=g.parks_pct.astype(float)
  assert g.id.nunique()==(589 if county else 51 if label=='US51' else 271)
  return g,['parks_pct']
 be=label=='Beijing'
 g=pd.read_csv(bj if be else sh,parse_dates=['date'])
 if not be:
  g=g.groupby(['date','ring','inc_group','pop','inc_low','is_outer'],as_index=False)[['weq_cbd_tot','weq_sub_nonc']].sum()
 g['id']=g.ring+'_'+g.inc_group;g['cc']=label;g['weight']=g['pop'];g['low']=g.inc_low;g['sub']=g.is_outer
 g['eco']=g.w_eq_eco_common if be else g.weq_sub_nonc
 g['cbd']=g.w_eq_cbd_common if be else g.weq_cbd_tot
 return g,['eco','cbd']
def estimate(label,g,mode,outcome,minimum,nsrc,interaction=False):
 g=g.copy()
 g['ym']=(g.window+(3*day if mode!='daily' else 0*day)).dt.strftime('%Y-%m')
 g['unit_month']=cross(g,['id','ym'])
 spec='duration'
 terms=['d3','d4','d5']
 for h in [3,4,5]:g['d'+str(h)]=g.duration.eq(h)
 if interaction:
  spec='holiday_interaction'
  g['holiday']=g.duration.ge(3)
  g['holiday_low']=g.holiday*g.low
  g['holiday_sub']=g.holiday*g['sub']
  terms=['holiday','holiday_low','holiday_sub']
 key='/'.join(map(str,[label,mode,outcome,minimum,spec]))
 weight=None if label.startswith(('OECD6','US51')) else 'weight'
 cf={}
 if g.duration.nunique()>1 and g.duration.eq(2).any():
  cf=fit(key,g,outcome,terms,['unit_month'],['id','window'],weight)
 for term in terms:
  r=cf.get(term,{})
  treated=g[g[term].astype(bool)]
  nwin=treated.window.nunique()
  status='absent' if not nwin else 'absorbed or lacks reference' if not r else 'single treated window' if nwin==1 else 'estimated'
  rows.append(dict(sample=label,window=mode,min_days=minimum,outcome=outcome,unit='pp' if outcome=='parks_pct' else 'log points',specification=spec,term=term,reference='ordinary two-day weekend',status=status,source_units=nsrc,n_obs=len(g),n_units=g.id.nunique(),n_windows=g.window.nunique(),n_treated_windows=nwin,n_treated_obs=len(treated),n_reference_obs=g.duration.eq(2).sum(),n_partial=(g.days<7).sum() if mode!='daily' else 0,beta=r.get('beta'),se_cluster=r.get('se'),ci95_low=r.get('ci_low'),ci95_high=r.get('ci_high'),p_value=r.get('p'),fixed_effects='unit x year-month',clusters='unit + date/start',weights=weight or 'equal'))
def analyse(label):
 d0,ys=prep(label)
 assert not d0.duplicated(['date','id']).any()
 for mode in ['daily','monday','centered']+(['sunday'] if label.startswith('US') else []):
  mapping=pd.concat([windows(cc,mode) for cc in d0.cc.unique()])
  keys=['cc','window','duration','id']
  g=d0[['date','cc','id','weight','low','sub',*ys]].dropna().merge(mapping,on=['cc','date'])
  g=g.groupby(keys,observed=True,as_index=False).agg(days=('date','size'),weight=('weight','first'),low=('low','first'),sub=('sub','first'),**{y:(y,'mean') for y in ys})
  assert g.days.max()<=(1 if mode=='daily' else 7)
  g.to_parquet(tmp/f'{label}_{mode}.parquet')
  logs.append(g.groupby(['cc','window','duration']).days.agg(n='size',complete=lambda s:(s==(1 if mode=='daily' else 7)).sum(),mean_days='mean').reset_index().assign(sample=label,mode=mode))
  if 'eco' in ys:
   g['log_eco']=np.log(g.eco.clip(lower=1e-6));g['log_cbd']=np.log(g.cbd.clip(lower=1e-6))
   g['log_ratio']=g.log_eco-g.log_cbd
  for minimum in ([1] if mode=='daily' else [7,4]):
   h=g[g.days.ge(minimum)&g.duration.isin([2,3,4,5])]
   for y in (ys if 'eco' not in ys else ['log_ratio','log_cbd','log_eco']):
    estimate(label,h,mode,y,minimum,d0.id.nunique())
    if label.startswith('US589'):estimate(label,h,mode,y,minimum,d0.id.nunique(),True)
 print(label,'done',flush=True)
def benchmark():
 daily=json.loads((root/'V2_FLAGSHIP_ECONOMETRIC_MASTER.json').read_text('utf8'))['models']
 daily['county/weekday/CBSA']=daily['county/all']
 daily['county/weekday/county_fips']=json.loads(Path('audit/sensitivity.json').read_text('utf8'))['county_fips']
 for key,label,n,terms,ref in [
 ('global/pooled/parks_pct','OECD6',271,['r3d','r4d','r5d'],'two-day runs'),
 ('beijing/full/ratio','Beijing',12,['rest_3_5d','rest_3_5d_x_low','rest_3_5d_x_outer_low'],'two-day runs'),
 ('shanghai/ratio','Shanghai',12,['r3d','r3d_x_low'],'two-day runs'),
 *[('county/weekday/'+cl,'US589',589,['hol_wkday','hol_x_low'],'ordinary weekdays') for cl in ['CBSA','county_fips']]]:
  m=daily[key]
  for term in terms:
   r=m['coefficients'][term]
   rows.append(dict(sample=label,window='daily_reference',min_days=1,outcome=m['outcome'],unit='pp' if m['outcome']=='parks_pct' else 'log points',specification=key,term=term,reference=ref,status='reference specification',source_units=n,n_obs=m['n'],n_windows=m['clusters'].get('date_str',m['clusters'].get('date')),beta=r['beta'],se_cluster=r['se'],ci95_low=r['ci_low'],ci95_high=r['ci_high'],p_value=r['p'],fixed_effects=' + '.join(m['fe']),clusters=' + '.join(m['clusters']),weights=m['weight'] or 'equal'))
 weekly=daily
 for period,model,term in [('all','duration','h3d')]+[(p0,'season','warm_x_low') for p0 in ['all','archive_pre','archive_post','pre','post']]:
  m=weekly[f'weekly/{period}/{model}'];r=m['coefficients'][term]
  rows.append(dict(sample='US382',window='independent_weekly',min_days=7,outcome='weekly participation',unit='pp',specification=period+'_'+model,term=term,reference='normal weeks' if term=='h3d' else 'normal weeks, May-Oct x low, core/inner',status='separate extensive margin',source_units=382,n_obs=m['n'],n_units=m['clusters']['CBSA'],n_windows=m['clusters']['Week'],beta=r['beta'],se_cluster=r['se'],ci95_low=r['ci_low'],ci95_high=r['ci_high'],p_value=r['p'],fixed_effects=' + '.join(m['fe']),clusters='Week + CBSA',weights='pop'))
if __name__=='__main__':
 for label in ['OECD6','US589','Beijing','Shanghai','US51','OECD6_all_dates','US589_all_dates']:analyse(label)
 inst=pd.read_csv(next(Path('tables').glob('T422_1*')),parse_dates=['date','holiday_block_start','holiday_block_end'])
 inst['is_holiday']=inst.is_holiday|inst.is_statutory_holiday|inst.observance.eq('federal public service only')
 inst['is_rest']=inst.institutional_rest
 cal=inst
 analyse('OECD6_institutional')
 benchmark()
 save(pd.DataFrame(rows),'2_natural_week_vs_holiday_centered_7d')
 pd.concat(logs).to_csv('audit/window_support.csv',index=False)
 dump('audit/window_models.json',models)

