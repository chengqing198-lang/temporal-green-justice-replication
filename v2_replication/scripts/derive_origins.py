import pandas as pd,numpy as np,pyarrow.dataset as ds,json,sys
from pathlib import Path
UPSTREAM=a=Path(sys.argv[1])
root=Path(__file__).resolve().parents[1]/'inputs'
out=root/'additional'
sh=next(root.glob('24*/shanghai*.csv'))
params=json.loads((out/'gamma.json').read_text())
def unit_welfare(city):
    """Project and filter the pilot's OD inputs before converting batches to pandas."""
    bj = city=='beijing'
    proc = UPSTREAM/'data/processed'
    raw = UPSTREAM/'data/raw_beijing'
    uid,pop,hp = (('unit_id','unit_population','unit_housing_price_anjuke2025_scale_yuan_m2')
                  if bj else ('node_id','exp_pop','housing_p'))
    cols = [uid,pop,hp,'ring'] + (['od_active'] if bj else [])
    u = pd.read_parquet(UPSTREAM/f'outputs/stage2_benchmark/{city}_unit_b1_b6_metrics.parquet',columns=cols)
    u = u[(u[pop]>0)&(u[hp]>0)&(u.od_active if bj else True)].set_index(uid)
    u['income'] = u.groupby('ring',observed=True)[hp].transform(
        lambda s: pd.qcut(s,3,labels=['Low','Mid','High']).astype(str))
    if bj:
        cal = pd.read_csv(raw/'calendar.csv',parse_dates=['date']).sort_values('date')
        rest = cal.calendar_day_type.isin(['rest_day','public_holiday','spring_festival'])
        runs = rest.ne(rest.shift()).cumsum()
        dates = cal.loc[rest & (rest.groupby(runs).transform('size')<=2) & cal.calendar_day_type.ne('spring_festival'),'date'].dt.date
        parks = pd.read_parquet(proc/'beijing_parks_enriched.parquet',columns=['park_id','is_core_pocket_park','is_pure_eco_park'])
        park_ids = parks.loc[~parks.is_core_pocket_park & parks.is_pure_eco_park,'park_id']
        path = raw/'daily_unit_park_visits.parquet'
        flow, edge_id = 'daily_visit_flow',uid
        gamma_name = 'Suburban_pure_eco'
    else:
        cal = pd.read_csv(UPSTREAM/'outputs/stage1_foundation/shanghai_2014_calendar_and_weather.csv')
        dates = cal.loc[(cal.complete_graph_count==4)&cal.calendar_day_type.eq('rest_day'),'date']
        parks = pd.read_parquet(proc/'shanghai_parks.parquet',columns=['park_id','is_core_pocket_park','is_large_eco_park_gt10ha','dist_shanghai_cbd_km'])
        park_ids = parks.loc[~parks.is_core_pocket_park & parks.is_large_eco_park_gt10ha & (parks.dist_shanghai_cbd_km>12),'park_id']
        path = proc/'shanghai_greenmove_edges.parquet'
        flow, edge_id = 'flow','poly_id'
        gamma_name = 'Suburban_large_gt12km'
    filt = ds.field('date').isin(dates.tolist()) & ds.field('park_id').isin(park_ids.tolist()) & (ds.field(flow)>0)
    if not bj:
        filt = filt & ds.field('segment').isin(['morning','noon','afternoon','evening'])
    gamma = params[city]
    totals = np.zeros(len(u))
    scan = ds.dataset(path).scanner(columns=[edge_id,flow]+([] if bj else ['commuter_ratio']),
                                    filter=filt,batch_size=250000,batch_readahead=2)
    for batch in scan.to_batches():
        frame = batch.to_pandas()
        idx = u.index.get_indexer(frame[edge_id])
        valid = idx>=0
        w = frame[flow] if bj else frame[flow]*(1-frame.commuter_ratio)
        totals += np.bincount(idx[valid],weights=w[valid],minlength=len(u))
    print(city,len(dates),len(park_ids),gamma,flush=True)
    u['flow_per_day']=totals/len(dates)
    u['weq'] = 1000/u[pop]*(totals/len(dates))/gamma
    return u.rename(columns={hp:'price',pop:'population'})



for city in ['beijing','shanghai']:
 be=city=='beijing'
 u=pd.read_parquet(a/f'outputs/stage2_benchmark/{city}_unit_b1_b6_metrics.parquet').set_index('unit_id' if be else 'node_id')
 w=unit_welfare(city)
 u['income']=w.income.reindex(u.index).fillna('Unpriced')
 u['area']=u.unit_area_m2/1e6 if be else u.area_poly
 u['pop']=u.unit_population if be else u.exp_pop
 proc0=a/'data/processed'
 park=pd.read_parquet(proc0/('beijing_parks_enriched.parquet' if be else 'shanghai_parks.parquet')).set_index('park_id')
 cbd=park.is_core_pocket_park
 eco=~cbd & (park.is_pure_eco_park if be else park.is_large_eco_park_gt10ha & (park.dist_shanghai_cbd_km>12))
 edges=a/'data/raw_beijing/daily_unit_park_visits.parquet' if be else proc0/'shanghai_greenmove_edges.parquet'
 origin,flow=('unit_id','daily_visit_flow') if be else ('poly_id','flow')
 filt=ds.field(flow)>0
 if not be:filt=filt & ds.field('date').isin(pd.read_csv(sh).date.unique().tolist()) & ds.field('segment').isin(['morning','noon','afternoon','evening'])
 pairs=np.zeros((len(u),len(park)),dtype=bool)
 active=np.zeros(len(u),bool)
 for batch in ds.dataset(edges).scanner(columns=[origin,'park_id'],filter=filt,batch_size=400000,batch_readahead=2).to_batches():
  t=batch.to_pandas()
  i=u.index.get_indexer(t[origin]);j=park.index.get_indexer(t.park_id);good=(i>=0)&(j>=0)
  active[i[i>=0]]=True
  pairs[i[good],j[good]]=True
 u['active']=active
 u['pocket']=pairs[:,cbd].sum(axis=1)
 u['eco']=pairs[:,eco].sum(axis=1)
 u['both']=(u.eco>0)&(u.pocket>0)

 if be:
  prices=pd.read_csv(a/'data/raw_beijing/residential_units.csv',dtype={'unit_id':str}).set_index('unit_id')
  prices.index=prices.index.astype(w.index.dtype)
  assert np.allclose(w.price,prices.loc[w.index,'unit_housing_price_anjuke2025_scale_yuan_m2'])
  w['source']=prices.unit_housing_price_source
  print(w.source.value_counts(),pairs.any(axis=0).sum(),flush=True)
 else:print('broad',park.is_large_eco_park_gt10ha.sum())
 w.drop(columns=['weq']).to_parquet(out/(city+'_flows.parquet'))
 u[['ring','area','pop','dist_nearest_rail_km','active','pocket','eco','both']].to_parquet(out/(city+'_support.parquet'))
