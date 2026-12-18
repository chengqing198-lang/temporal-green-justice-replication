from events import *
from scipy.stats import t
from bootstrap import unit_welfare
res={}
s=fe['daily']('us_county_daily_mobility_2020_2022','county_fips')
s=s[s.county_role.isin(['core_county','suburban_county'])&s.inc_tertile.isin(['High','Mid','Low'])].copy()
res['eligible']=s.county_fips.nunique()
s=s[s.dow<5].copy()
s['dow_str']=s.dow.astype(str)
s['state']=s.county_fips.astype(str).str.zfill(5).str[:2]
flags=['2020-11-27','2021-11-26']
for mode in ['baseline','recode','delete']:
 w=s.copy()
 if mode=='recode':w.loc[w.date_str.isin(flags),'is_holiday']=False
 if mode=='delete':w=w[~w.date_str.isin(flags)].copy()
 w['hol_wkday']=w.is_holiday
 w['hol_x_low']=w.is_holiday*w.inc_tertile.eq('Low')
 w['hol_x_sub']=w.is_holiday*w.county_role.eq('suburban_county')
 terms=['hol_wkday','hol_x_low','hol_x_sub']
 g=w.dropna(subset=['parks_pct','county_fips_ym','dow_str','date_str','CBSA','E_TOTPOP',*terms]).query('E_TOTPOP>0')
 res[mode+'_counts']=[g.county_fips.nunique(),g[g.groupby('county_fips_ym').is_holiday.transform('nunique')==2].county_fips.nunique(),g[g.is_holiday].date.nunique()]
 for cl in (['CBSA','state','county_fips'] if mode=='baseline' else ['CBSA']):
  for adj in [False,True]:
   name=mode+'_'+cl+('_work' if adj else '')
   r=fit(name,w,'parks_pct',terms+['work_pct']*adj,['county_fips_ym','dow_str'],['date_str',cl],'E_TOTPOP')
   res[name]=r['hol_x_low']
   if cl=='county_fips' and not adj:res[cl]=models[name]
m=pd.read_csv(bj).merge(pd.read_csv(match)[['date','event_date','role','within_role_weight']],on='date')
m['event']=m.role.eq('event')
m['m_weight']=m.within_role_weight*m['pop']
m['outer']=m.event*m.is_outer
m['low']=m.event*m.inc_low
m['triple']=m.outer*m.inc_low
def matched(terms,cl):
 return fit(cl,m,'log_w_eq_cbd_common',terms+['temp_c','precip_mm'],['stratum','event_date'],[cl],'m_weight')
r=matched(['event','low','outer','triple'],'event_date')['triple']
res['event_cluster']={**r,'p_t5':2*t.sf(abs(r['beta']/r['se']),m.event_date.nunique()-1)}
# Rebase both indicators so event is the fitted total at outer=low=1.
m['inner']=m.event*(1-m.is_outer)
m['higher']=m.event*(1-m.inc_low)
m['joint']=m.inner*m.higher
res['total']=matched(['event','inner','higher','joint'],'date')['event']
master0=json.loads((root/'V2_FLAGSHIP_ECONOMETRIC_MASTER.json').read_text('utf8'))['models']
for label,key,term in [('beijing','beijing/full/ratio','rest_3_5d'),('shanghai','shanghai/ratio','r3d')]:
 v=master0[key]['coefficients']
 res[label+'_gap']=100*np.exp(v[term]['beta'])*np.expm1(v[term+'_x_low']['beta'])
u=unit_welfare('beijing')
for label,g in [('all',u),('direct',u[u.source!='lianjia_2019_scaled_only'])]:
 h=np.average(g.price,weights=g.population)
 q=g[g.ring.isin(['suburban','exurban'])]
 def money(k,inc):
  f=q[q.income==inc]
  return np.average(f.weq*(1.2+9.5*k*(f.price/h)**.7),weights=f.population)
 res[label]=[len(g),len(q),*[money(k,'High')/money(k,'Low') for k in [0,1]]]
dump('audit/sensitivity.json',res)
print(res,flush=True)
