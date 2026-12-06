from paths import D,OUT,PROC,RAW
from concentrated import Block,fit
import sys,gc
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.sparse import csr_matrix

BJ=OUT/'beijing_models.csv'
SH=OUT/'shanghai_models.csv'
WX=['temperature_mean_c','precipitation_sum_mm','wind_speed_max_kmh']

def save(path,rows,**meta):
    frame=pd.DataFrame(rows).assign(**meta)
    if path.exists():
        old=pd.read_csv(path,float_precision='round_trip')
        keep=~old['model_id'].eq(meta['model_id'])
        frame=pd.concat([old.loc[keep],frame],ignore_index=True)
    frame.to_csv(path,index=False)

class Beijing:
    def __init__(self):
        self.cal=pd.read_csv(D/'beijing_matched_days.csv')
        self.dates=pd.Index(sorted(self.cal.date.unique()))
        self.u=pd.read_csv(D/'beijing_origins.csv',dtype={'unit_id':str},float_precision='round_trip').set_index('unit_id').sort_index()
        self.p=pd.read_csv(D/'beijing_parks.csv').set_index('park_id').sort_index()
        self.nu=len(self.u)
        self.wx=pd.read_parquet(RAW/'park_daily_weather.parquet')
        self.wx.date=self.wx.date.astype(str)
        self.w={k:self.wx.pivot(index='park_id',columns='date',values=k).reindex(index=self.p.index,columns=self.dates).to_numpy() for k in WX}
        self.E=self.u.exposure_iqr.to_numpy()
        pair=pd.read_parquet(PROC/'beijing_event_active_pairs.parquet')
        self.bits=np.zeros((len(self.p),self.nu),np.uint8)
        self.bits[self.p.index.get_indexer(pair.park_id),self.u.index.get_indexer(pair.unit_id)]=pair.event_membership_bits
        del pair
        f=pq.ParquetFile(PROC/'beijing_makeup_weekend_dyadic_panel.parquet')
        n=f.metadata.num_rows;key=np.empty(n,np.int32);val=np.empty(n);off=0
        for rg in range(f.num_row_groups):
            d=f.read_row_group(rg,use_threads=False).to_pandas(date_as_object=False)
            ix=self.u.index.get_indexer(d.unit_id);jx=self.p.index.get_indexer(d.park_id)
            tx=self.dates.get_indexer(d.date.dt.strftime('%Y-%m-%d'))
            key[off:off+len(d)]=(jx*self.nu+ix)*len(self.dates)+tx
            val[off:off+len(d)]=d.daily_visit_flow;off+=len(d)
        order=np.argsort(key,kind='stable');key=key[order];val=val[order];del order
        self.raw=csr_matrix((val,key%len(self.dates),np.r_[0,np.cumsum(np.bincount(key//len(self.dates),minlength=len(self.p)*self.nu))]),shape=(len(self.p)*self.nu,len(self.dates)))
        self.events=self.cal.event_date.unique()
    def blocks(self,cal,panel,eco_col,split=None,permutation=False):
        idx=self.dates.get_indexer(cal.date); work=cal.role.eq('event').to_numpy()
        labels=['work_E','work_core','work_E_core','rest_eco','rest_E_eco']
        blocks=[];Z=[]
        for j,(_,p) in enumerate(self.p.iterrows()):
            unit=np.flatnonzero(self.bits[j]&int(np.bitwise_or.reduce(cal.event_bit)))
            if split is not None:unit=unit[self.u.low_local_eco_supply_flag.to_numpy()[unit]==split]
            if not len(unit):continue
            risk=(self.bits[j,unit,None]&cal.event_bit.to_numpy())>0
            y=self.raw[j*self.nu+unit,:][:,idx].toarray()*risk
            if panel=='positive':risk=y>0
            wx=np.column_stack([self.w[k][j,idx] for k in WX])
            # An unobserved destination-day is only dropped if weather is unavailable.
            valid=np.isfinite(wx).all(1)
            risk[:,~valid]=False;y[:,~valid]=0;wx[~valid]=0
            wx=(wx-wx.mean(0))/[10,10,10]
            E=self.E[unit];core=float(p.is_core_pocket_park);eco=float(p[eco_col])
            z=np.column_stack([E,np.full(len(E),core),E*core,-np.full(len(E),eco),-E*eco])
            if permutation:Z.append(z[(y.sum(1)>0)&risk.any(1)])
            block=Block(unit,y,risk,z[:,:0] if permutation else z,wx,work)
            if block.n:blocks.append(block)
            elif permutation:Z.pop()
        return blocks,labels,Z
    def run(self,cal,panel,kind,eco='is_pure_eco_park',split=None):
        mid=f'{kind}_{panel}_{eco}_{split}'
        if BJ.exists() and mid in set(pd.read_csv(BJ,usecols=['model_id']).model_id):return
        bl,labels,_=self.blocks(cal,panel,eco,split)
        rows=fit(bl,labels,cal.date,self.nu)
        for r in rows:
            if '_E' in r['term']:
                r['irr_per_iqr']=np.exp(r['beta']);r['irr_per_sd']=np.exp(r['beta']*self.E.std())
        save(BJ,rows,model_id=mid,design=kind,panel=panel,ecology=eco,supply_split=str(split))
        print(mid,rows[-1]['beta'],flush=True)
    def placebo(self,panel='balanced'):
        bl,labels,Z=self.blocks(self.cal,panel,'is_pure_eco_park',permutation=True)
        theta,stats=fit(bl,[],self.cal.date,self.nu,cluster=False,return_state=True)
        moment=np.zeros((len(self.cal),len(labels)))
        for b,z in zip(bl,Z):
            q,p0,p1=b.parts(np.r_[0,theta[3:]],theta[:3])
            prob=(1-q[:,None])*p0[b.group]+q[:,None]*p1[b.group]
            moment+=(b.obs.toarray()-b.mass[:,None]*prob).T@z
        work=self.cal.role.eq('event').to_numpy()
        observed=moment[work].sum(0)
        rng=np.random.default_rng(20261206)
        pool=[g.index[g.role=='control'].to_numpy() for _,g in self.cal.groupby('event_date',sort=True)]
        draws=np.array([[rng.choice(g) for g in pool] for _ in range(200)])
        fake=moment[draws].sum(1)
        df=pd.DataFrame(fake,columns=labels)
        for i in range(6):df[f'fake_event_{i+1}']=self.cal.date.to_numpy()[draws[:,i]]
        suffix='' if panel=='balanced' else '_positive'
        df.to_csv(OUT/f'beijing_placebo_200_scores{suffix}.csv',index=False)
        save(BJ,[dict(term=k,score=observed[i],permutation_p=(1+(np.abs(fake[:,i])>=abs(observed[i])).sum())/201,**stats) for i,k in enumerate(labels)],model_id='placebo'+suffix,design='conditional_null_score',panel=panel,ecology='is_pure_eco_park')
