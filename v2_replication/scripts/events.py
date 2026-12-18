from base import *
fe=runpy.run_path(str(master))
fit=fe['fit']; models=fe['MODELS']; cross=fe['crossing']
def events():
 data=pd.read_csv(bj)
 m=data.merge(pd.read_csv(match)[['date','role','event_date','within_role_weight']],on='date')
 m['event']=m.role.eq('event')
 m['m_weight']=m.within_role_weight*m['pop']
 m['work_x_outer']=m.event*m.is_outer
 m['work_x_low']=m.event*m.inc_low
 m['work_x_outer_low']=m.work_x_outer*m.inc_low
 ev=m[m.event].drop_duplicates('date').sort_values('date').set_index('date')
 assert len(ev)==6
 ev['context']=['National Day / Mid-Autumn Festival']*2+["New Year’s Day","Spring Festival","Spring Festival","Labour Day"]
 rain=ev.index[ev.precip_mm>=1].tolist()
 bounds=[0,30]
 extreme=ev.index[~ev.temp_c.between(*bounds)].tolist()
 print(ev[['temp_c','wind_kmh','precip_mm']],bounds)
 rows=[]
 for y in ['log_w_eq_cbd_common','log_w_eq_eco_common','log_ratio_common_gamma']:
  for tag,drop in [('full',[]),*[('loeo',[dt]) for dt in ev.index],('exclude_rain',rain),('exclude_extreme',extreme),('exclude_both',sorted(set(rain+extreme)))]:
   for extra in [False,True]:
    g=m[~m.event_date.isin(drop)]
    terms=['event','work_x_low','work_x_outer','work_x_outer_low','temp_c','precip_mm']+['wind_kmh']*extra
    name=f'{y}_{tag}_{len(rows)}'
    r=fit(name,g,y,terms,['stratum','event_date'],['date'],'m_weight')['work_x_outer_low']
    if tag=='full':print(y,extra,r)
    if tag=='full' and y=='log_w_eq_cbd_common' and not extra:assert round(r['beta'],3)==-.239 and abs(r['p']-4.96e-6)<1e-8
    meta=ev.loc[drop] if drop else ev
    rows.append(dict(outcome=y,spec=tag,controls='+'.join(terms[4:]),dropped_event_date='|'.join(drop),dropped_holiday_context='|'.join(meta.context) if drop else '',event_temp_c=meta.temp_c.mean(),event_precip_mm=meta.precip_mm.mean(),event_wind_kmh=meta.wind_kmh.mean(),n_events=g.event_date.nunique(),n_obs=models[name]['n'],n_date_clusters=g.date.nunique(),beta_work_x_outer_low=r['beta'],se_cluster=r['se'],ci95_low=r['ci_low'],ci95_high=r['ci_high'],p_value=r['p']))
 save(pd.DataFrame(rows),'3_beijing_loeo_makeup_weekends')
 dump('audit/events.json',dict(temp_inclusive_bounds=bounds,rain_mm=1,models=models))
if __name__=='__main__':events()
