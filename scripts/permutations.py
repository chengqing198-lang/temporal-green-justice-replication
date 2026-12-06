"""Refit the complete pooled balanced PPML under each pre-drawn reassignment."""
from paths import OUT
from beijing import Beijing
import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.linalg import solve
from threadpoolctl import threadpool_limits

def run():
    bj=Beijing()
    blocks,labels,_=bj.blocks(bj.cal,'balanced','is_pure_eco_park')
    offsets=np.cumsum([0]+[len(b.mask) for b in blocks])
    group=np.concatenate([b.group+off for b,off in zip(blocks,offsets)]).astype(np.int32)
    Z=np.concatenate([b.z for b in blocks]);mass=np.concatenate([b.mass for b in blocks])
    mask=np.vstack([b.mask for b in blocks]);ng=len(mask)
    wx=np.concatenate([np.broadcast_to(b.weather,(len(b.mask),*b.weather.shape)) for b in blocks])
    zdate=sum(b.obs.T@b.z for b in blocks);yt=sum(b.yt for b in blocks)
    ywth=sum(b.yt@b.weather for b in blocks); total=mass.sum()
    T,K=zdate.shape; L=3
    cal=bj.cal.reset_index(drop=True)
    del bj,blocks
    def agg(a):return np.bincount(group,a,minlength=ng)
    def estimate(work):
        obs=np.r_[zdate[work].sum(0),ywth,yt[1:]]
        theta=np.zeros(len(obs))
        for it in range(25):
            w=np.exp(np.r_[0,theta[K+L:]]+wx@theta[K:K+L])*mask
            w1=w*work;w0=w-w1
            a=w1.sum(1);c=w0.sum(1)
            with np.errstate(divide='ignore'):odds=np.log(a)-np.log(c)
            q=expit(Z@theta[:K]+odds[group])
            p1=w1/np.where(a>0,a,1)[:,None];p0=w0/np.where(c>0,c,1)[:,None]
            m1=agg(mass*q);m0=agg(mass*(1-q)); counts=p1*m1[:,None]+p0*m0[:,None]
            g=obs-np.r_[Z.T@(mass*q),np.einsum('gt,gtw->w',counts,wx),counts.sum(0)[1:]]
            if np.linalg.norm(g)/total<2e-13:break
            v=mass*q*(1-q); av=agg(v)
            H=np.zeros((len(obs),len(obs)))
            H[:K,:K]=(Z.T*v)@Z
            b0=np.c_[np.einsum('gt,gtw->gw',p0,wx),p0[:,1:]]
            b1=np.c_[np.einsum('gt,gtw->gw',p1,wx),p1[:,1:]]
            delta=b1-b0
            H[:K,K:]=np.array([agg(v*col)@delta for col in Z.T])
            H[K:K+L,K:K+L]=np.einsum('gt,gtw,gtv->wv',counts,wx,wx)
            H[K:K+L,K+L:]=np.einsum('gt,gtw->wt',counts,wx)[:,1:]
            H[K+L:,K+L:]=np.diag(counts.sum(0)[1:])
            H=np.triu(H)+np.triu(H,1).T
            H[K:,K:]+=((delta.T*av)@delta-(b0.T*m0)@b0-(b1.T*m1)@b1)
            theta+=solve(H,g,assume_a='sym')
        norm=np.linalg.norm(g)
        assert norm/total<1e-11
        return dict(zip(labels,theta[:K]),grad_norm=norm,grad_per_flow=norm/total,iterations=it+1)
    with threadpool_limits(limits=2):
        obs=estimate(cal.role.eq('event').to_numpy())
        source=pd.read_csv(OUT/'beijing_models.csv',float_precision='round_trip')
        ref=source.query("model_id=='pooled_balanced_is_pure_eco_park_None'").set_index('term')
        diff=max(abs(ref.loc[k,'beta']-obs[k]) for k in labels)
        assert diff<1e-11,diff
        dates=pd.read_csv(OUT/'beijing_placebo_200_scores.csv').filter(like='fake_event_')
        path=OUT/'beijing_placebo_200_ppml.csv'
        rows=pd.read_csv(path,float_precision='round_trip').to_dict('records') if path.exists() else []
        for i in range(len(rows),len(dates)):
            work=np.zeros(T,bool)
            for e,(event,sub) in enumerate(cal.groupby('event_date',sort=True)):
                work[sub.index[sub.date==dates.iloc[i,e]]]=True
            assert work.sum()==6
            rows.append(dict(draw=i+1,**estimate(work)))
            if (i+1)%5==0:
                pd.DataFrame(rows).to_csv(path,index=False)
                print('permutation',i+1,flush=True)
        pd.DataFrame(rows).to_csv(path,index=False)
        from paths import dump
        dump('beijing_permutation_inference.json',dict(replicates=200,observed_cross_solver_max_abs_diff=diff,
            terms={k:dict(beta_observed=obs[k],p_two_sided=(1+sum(abs(r[k])>=abs(obs[k]) for r in rows))/201) for k in labels}))
if __name__=='__main__':run()

