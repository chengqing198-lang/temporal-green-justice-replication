from paths import D, PROC
from concentrated import Block,fit
from beijing import SH,save
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.sparse import csr_matrix

def run():
    unit=pd.read_csv(D/'shanghai_origins.csv').set_index('node_id')
    park=pd.read_csv(D/'shanghai_parks.csv').set_index('park_id')
    graph=pd.read_csv(D/'shanghai_coverage.csv').query('complete')
    reg=graph.drop_duplicates('date').set_index('date').regime
    matched=pd.read_csv(D/'shanghai_matched_days.csv').query("event_date=='2014-01-26' and complete_graph_count==4")
    events={'matched':sorted(matched.date),'regular':sorted(reg[reg.isin(['regular_workday','rest_day'])].index)}
    f=pq.ParquetFile(PROC/'shanghai_greenmove_edges.parquet')
    dateidx=pd.Index(sorted(reg.index))
    segments=['morning','noon','afternoon','evening','all_day']
    nu=len(unit)
    for seg in segments:
        rows=[];ts=[];flows=[];comm=[]
        for j in range(f.num_row_groups):
            b=f.read_row_group(j,columns=['segment','date'],use_threads=False).to_pandas()
            if b.date.iat[0] not in reg or (seg!='all_day' and b.segment.iat[0]!=seg):continue
            d=f.read_row_group(j,columns=['poly_id','park_id','flow','commuter_ratio'],use_threads=False).to_pandas()
            key=park.index.get_indexer(d.park_id)*nu+unit.index.get_indexer(d.poly_id)
            rows.append(key.astype(np.int32));ts.append(np.full(len(d),dateidx.get_loc(b.date.iat[0]),np.int16))
            flows.append(d.flow.to_numpy());comm.append((d.flow*d.commuter_ratio).to_numpy())
        key=np.concatenate(rows);t=np.concatenate(ts)
        shape=(nu*len(park),len(dateidx))
        total=csr_matrix((np.concatenate(flows),(key,t)),shape=shape)
        com=csr_matrix((np.concatenate(comm),(key,t)),shape=shape)
        del rows,ts,flows,comm,key,t
        for design,dates in events.items():
            work=reg.loc[dates].isin(['adjusted_workday','regular_workday']).to_numpy()
            ix=dateidx.get_indexer(dates)
            for outcome in ['total','commuter','noncommuter']:
                mid=f'{design}_{seg}_{outcome}'
                if SH.exists() and mid in set(pd.read_csv(SH,usecols=['model_id']).model_id):continue
                blocks=[]
                for j,(_,p) in enumerate(park.iterrows()):
                    sub=total[j*nu:(j+1)*nu,:][:,ix].tocsr()
                    i=np.flatnonzero(np.diff(sub.indptr))
                    if not len(i):continue
                    y=sub[i].toarray()
                    if outcome!='total':
                        c=com[j*nu+i,:][:,ix].toarray()
                        y=c if outcome=='commuter' else y-c
                    outer=unit.corridor.to_numpy()[i]=='outer_rail'
                    small=int(p.is_pocket_park_le3ha and not p.is_core_pocket_park)
                    core=int(p.is_core_pocket_park);large=int(p.is_large_eco_park_gt10ha)
                    z=np.column_stack([outer,np.full(len(i),small),np.full(len(i),core),np.full(len(i),large),outer*small,outer*core,outer*large])
                    block=Block(i,y,np.ones(y.shape,bool),z,np.empty((len(ix),0)),work)
                    if block.n:blocks.append(block)
                terms=['work_outer','work_small_noncore','work_core','work_large','work_outer_small','work_outer_core','work_outer_large']
                estimates=fit(blocks,terms,dates,nu)
                save(SH,estimates,model_id=mid,design=design,segment=seg,outcome=outcome,panel='complete_graph_at_risk')
                print(mid,flush=True)

