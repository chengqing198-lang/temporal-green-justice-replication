"""Exact 359-date pair likelihood via byte-packed date support and role-specific date FEs."""
from paths import D,RAW,OUT
from beijing import BJ,save
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.special import expit
from scipy.stats import norm

BITS=((np.arange(256)[:,None]>>np.arange(8))&1).astype(float)
class Regular:
    def __init__(self):
        self.u=pd.read_csv(D/'beijing_origins.csv',dtype={'unit_id':str},float_precision='round_trip').sort_values('unit_id').set_index('unit_id')
        p=pd.read_csv(D/'beijing_parks.csv').sort_values('park_id').set_index('park_id')
        self.p=p
        c=pd.read_csv(RAW/'calendar.csv')
        work=c.loc[c.calendar_day_type=='regular_workday','date'].tolist()
        rest=c.loc[c.calendar_day_type=='rest_day','date'].tolist()
        self.date=pd.DatetimeIndex(work+rest)
        self.wk=len(work);self.T=len(self.date)
        assert self.wk==264 and self.T==359
        lookup=np.zeros((len(self.u),len(p)),bool)
        dp=pq.ParquetFile(RAW/'unit_park_distances.parquet')
        for d in dp.iter_batches(columns=['unit_id','park_id'],batch_size=65536,use_threads=False):
            df=d.to_pandas()
            lookup[self.u.index.get_indexer(df.unit_id),p.index.get_indexer(df.park_id)]=True
        self.i,self.j=(x.astype(np.int32) for x in np.where(lookup))
        self.lookup=np.full(lookup.shape,-1,np.int32);self.lookup[self.i,self.j]=np.arange(len(self.i))
        n=len(self.i); self.mask=np.zeros(((self.T+7)//8,n),np.uint8)
        self.mass=np.zeros(n);self.yw=np.zeros(n);self.yt=np.zeros(self.T)
        self.npositive=0
        for k,t,y in self.scan():
            np.add.at(self.mass,k,y);work=t<self.wk
            np.add.at(self.yw,k[work],y[work]);self.yt+=np.bincount(t,y,minlength=self.T)
            np.bitwise_or.at(self.mask,(t//8,k),np.left_shift(1,t%8).astype(np.uint8))
            self.npositive+=len(t)
        self.E=self.u.exposure_iqr.to_numpy()[self.i]
        self.core=self.p.is_core_pocket_park.to_numpy()[self.j]
        self.Z=np.column_stack((np.ones(n),self.E,self.core,self.E*self.core))
        self.sum=self.mass.sum()
    def scan(self):
        src=pq.ParquetFile(RAW/'daily_unit_park_visits.parquet',pre_buffer=False)
        for rg in range(src.num_row_groups):
            for b in src.iter_batches(row_groups=[rg],batch_size=65536,use_threads=False):
                d=b.to_pandas(date_as_object=False);t=self.date.get_indexer(d.date);sel=t>=0
                k=self.lookup[self.u.index.get_indexer(d.unit_id),self.p.index.get_indexer(d.park_id)]
                assert (k>=0).all()
                yield k[sel],t[sel],d.daily_visit_flow.to_numpy()[sel]
    def pair_sum(self,w,start,end,pos):
        if not pos:return w[start:end].sum()
        out=np.zeros(len(self.i))
        for j in range(start//8,(end+7)//8):
            a=8*j;vals=np.zeros(8);s=max(start,a);e=min(end,a+8)
            vals[s-a:e-a]=w[s:e]
            out+=(BITS@vals)[self.mask[j]]
        return out
    def datesum(self,vals,w,start,end,pos):
        if not pos:return vals.sum()*w[start:end]
        res=np.zeros(self.T)
        for j in range(start//8,(end+7)//8):
            a=j*8;e=min(a+8,end)
            mass=np.bincount(self.mask[j],vals,minlength=256)
            res[a:e]=(mass@BITS)[:e-a]*w[a:e]
        return res[start:end]
    def estimate(self,pos):
        w=self.yt.copy(); W=self.wk;T=self.T
        w[:W]/=w[:W].sum();w[W:]/=w[W:].sum()
        z=self.Z
        beta=np.zeros(4)
        for it in range(150):
            a=self.pair_sum(w,0,W,pos);b=self.pair_sum(w,W,T,pos)
            with np.errstate(divide='ignore',invalid='ignore'): off=np.log(a)-np.log(b)
            off=np.nan_to_num(off,nan=0,posinf=1000,neginf=-1000)
            for inner in range(20):
                q=expit(off+z@beta);v=self.mass*q*(1-q)
                g=z.T@(self.yw-self.mass*q)
                if np.linalg.norm(g)/self.sum<3e-14:break
                beta+=np.linalg.solve((z.T*v)@z,g)
            aw=np.divide(q,a,out=np.zeros_like(q),where=np.asarray(a)>0)
            br=np.divide(1-q,b,out=np.zeros_like(q),where=np.asarray(b)>0)
            pred=np.r_[self.datesum(self.mass*aw,w,0,W,pos),self.datesum(self.mass*br,w,W,T,pos)]
            grad=np.linalg.norm(np.r_[g,self.yt-pred])
            if grad/self.sum<2e-13:break
            w*=self.yt/pred
            w[:W]/=w[:W].sum();w[W:]/=w[W:].sum()
        assert grad/self.sum<1e-11
        print('regular fit',pos,it,grad/self.sum,flush=True)
        # Alternate pair and date projections to obtain the efficient slope design.
        d=np.zeros((T,3));center=np.empty((len(q),3));H=np.empty((3,3))
        for k in range(3):
            zk=z[:,k+1]
            for loop in range(150):
                wd=w*d[:,k]
                dw=self.pair_sum(wd,0,W,pos);dr=self.pair_sum(wd,W,T,pos)
                cm=q*zk-aw*dw-br*dr
                nextd=np.r_[self.datesum(self.mass*aw*(zk-cm),w,0,W,pos),self.datesum(-self.mass*br*cm,w,W,T,pos)]/pred
                if np.max(abs(nextd-d[:,k]))<3e-12:break
                d[:,k]=nextd
            center[:,k]=cm;H[:,k]=z[:,1:].T@(self.mass*(q*(zk-cm)-aw*dw))
        inv=np.linalg.inv(H)
        return dict(beta=beta[1:],center=center@inv,dt=d@inv,zi=z[:,1:]@inv,w=w,aw=aw,br=br,
            gradient=grad,iterations=it+1,pos=pos,nu=len(self.u))
    def infer(self,state):
        s=state;T=self.T;n=len(self.i);nu=len(self.u);pc=np.zeros((n,3));C=np.zeros((nu,T,3))
        for k,t,y in self.scan():
            score=y[:,None]*((t<self.wk)[:,None]*s['zi'][k]-s['dt'][t]-s['center'][k])
            np.add.at(pc,k,score)
            np.add.at(C,(self.i[k],t),score)
        park=np.stack([np.bincount(self.j,pc[:,k],minlength=len(self.p)) for k in range(3)],axis=1)
        unit=C.sum(1);pair=(pc*pc).sum(0);del pc
        for t in range(T):
            m=self.mass*(s['aw'] if t<self.wk else s['br'])*s['w'][t]
            if s['pos']:m*=((self.mask[t//8]>>(t%8))&1)
            for k in range(3):
                eff=(s['zi'][:,k] if t<self.wk else 0)-s['dt'][t,k]-s['center'][:,k]
                C[:,t,k]-=np.bincount(self.i,m*eff,minlength=nu)
        uv=(unit*unit).sum(0);pv=(park*park).sum(0);dv=(C.sum(0)**2).sum(0)
        variances=dict(unit=uv,park=pv,date=dv,unit_date=uv+dv-(C*C).sum((0,1)),unit_park=uv+pv-pair)
        rows=[]
        for k,label in enumerate(['work_E','work_core','work_E_core']):
            b=s['beta'][k]
            r=dict(term=label,beta=b,gradient_l2_raw=s['gradient'],gradient_l2_per_flow=s['gradient']/self.sum,
                n_pairs=(self.mass>0).sum(),n_rows=self.npositive if s['pos'] else int((self.mass>0).sum())*T,
                n_positive=self.npositive,n_dates=T,n_event_dates=T,flow_mass=self.sum,iterations=s['iterations'])
            if '_E' in label:r.update(irr_per_iqr=np.exp(b),irr_per_sd=np.exp(b*self.u.exposure_iqr.std(ddof=0)))
            for kind,vs in variances.items():
                se=np.sqrt(vs[k]) if vs[k]>=0 else np.nan
                r.update({f'se_{kind}':se,f'p_{kind}':2*norm.sf(abs(b)/se),f'lo_{kind}':b-1.959963984540054*se,f'hi_{kind}':b+1.959963984540054*se})
            rows.append(r)
        panel='positive' if s['pos'] else 'balanced'
        save(BJ,rows,model_id='regular_'+panel,design='regular_264_vs_95',panel=panel)
def run():
    r=Regular()
    for pos in [False,True]:
        state=r.estimate(pos);r.infer(state);del state

