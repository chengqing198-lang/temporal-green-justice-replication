from base import *
import pyarrow.dataset as ds
def coverage(city):
 be=city=='beijing'
 u=pd.read_parquet(extra/(city+'_support.parquet'))
 u['income']=pd.read_parquet(tmp/(city+'.parquet')).income.reindex(u.index).fillna('Unpriced')
 active=u.active
 ev=pd.read_csv(match).query("role=='event'")
 rows=[]
 for ring in ['core','inner','suburban','exurban']:
  for inc in ['Low','Mid','High','Unpriced']:
   g=u[(u.ring==ring)&(u.income==inc)]
   both=g.both if inc!='Unpriced' else pd.Series(False,index=g.index)
   status='empty' if g.empty else 'unpriced' if inc=='Unpriced' else 'no paired destinations' if not both.any() else 'partial' if not both.all() else 'both destinations'
   rows.append(dict(city=city,ring=ring,income=inc,n_units=len(g),n_od_active_units=g.active.sum(),population_total=g['pop'].sum(),population_share_pct=100*g['pop'].sum()/u['pop'].sum(),land_area_km2=g.area.sum(),area_share_pct=100*g.area.sum()/u.area.sum(),rail_1km_coverage_pct=100*g.dist_nearest_rail_km.dropna().le(1).mean(),mean_dist_rail_km=g.dist_nearest_rail_km.mean(),n_rail_known=g.dist_nearest_rail_km.count(),active_od_pairs_cbd_pocket=g.pocket.sum(),active_od_pairs_suburban_eco=g.eco.sum(),matched_event_mean_temp_c=ev.temperature_mean_c.mean() if be and len(g) else np.nan,matched_event_mean_precip_mm=ev.precipitation_sum_mm.mean() if be and len(g) else np.nan,common_support_status=status,n_both_types=g.both.sum(),n_priced_both=both.sum(),pop_priced_both=g.loc[both,'pop'].sum(),area_priced_both_km2=g.loc[both,'area'].sum(),n_inactive=(~g.active).sum()))
 print(city,len(u),active.sum(),u.both.sum(),u.loc[u.income.eq('Unpriced'),'pop'].sum()/u['pop'].sum(),flush=True)
 assert sum(r['n_units'] for r in rows)==len(u)
 return rows
save(pd.DataFrame(coverage('beijing')+coverage('shanghai')),'4_beijing_shanghai_common_support_coverage')

