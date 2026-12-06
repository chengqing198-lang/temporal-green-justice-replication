"""Conditional Poisson likelihood, analytical information and profiled cluster scores."""
import numpy as np
from scipy.special import expit
from scipy.linalg import pinvh
from scipy.sparse import csr_matrix
from scipy.stats import norm

class Block:
    """One destination. Rows are pairs, columns are event-dates or dates."""
    def __init__(self,unit,y,risk,z,weather,work):
        keep=(y.sum(1)>0)&risk.any(1)
        self.unit=unit[keep]
        y=y[keep];risk=risk[keep];self.z=z[keep];self.weather=weather
        self.n=int(risk.sum());self.positive=int((y>0).sum())
        self.obs=csr_matrix(y)
        self.mass=y.sum(1); self.yt=y.sum(0)
        self.yw=y[:,work].sum(1)
        packed,inv=np.unique(np.packbits(risk,axis=1),axis=0,return_inverse=True)
        self.mask=np.unpackbits(packed,axis=1,count=risk.shape[1]).astype(bool)
        self.group=inv.ravel()
        self.work=work

    def parts(self,tau,b):
        v=tau+self.weather@b[self.z.shape[1]:]
        # The common offset cancels within each pair.
        w=np.exp(v-v.max())*self.mask
        w1=w*self.work;w0=w-w1
        a=w1.sum(1);c=w0.sum(1)
        p1=w1/np.where(a>0,a,1)[:,None];p0=w0/np.where(c>0,c,1)[:,None]
        with np.errstate(divide='ignore'):
            log_odds=np.log(a)-np.log(c)
        zb=self.z@b[:self.z.shape[1]]
        q=expit(zb+log_odds[self.group])
        return q,p0,p1

def fit(blocks,labels,physical,nu,cluster=True,return_state=False):
    blocks=[b for b in blocks if b.n]
    work=blocks[0].work; T=len(work); K=len(labels); L=blocks[0].weather.shape[1]
    dim=K+L+T-1
    total=sum(b.mass.sum() for b in blocks)
    def evaluate(theta):
        grad=np.zeros(dim); info=np.zeros((dim,dim))
        tau=np.r_[0,theta[K+L:]]
        for b in blocks:
            q,p0,p1=b.parts(tau,theta[:K+L])
            inv=b.group; ng=len(p0); diff=p1-p0
            def agg(v):return np.bincount(inv,v,minlength=ng)
            m1=agg(b.mass*q);m0=agg(b.mass*(1-q))
            pred=m1@p1+m0@p0
            gt=b.yt-pred
            grad[:K]+=b.z.T@(b.yw-b.mass*q)
            grad[K:K+L]+=b.weather.T@gt
            grad[K+L:]+=gt[1:]
            v=b.mass*q*(1-q); iv=agg(v)
            h=np.diag(pred)-(p1.T*m1)@p1-(p0.T*m0)@p0+(diff.T*iv)@diff
            hz=np.array([agg(col*v)@diff for col in b.z.T]).reshape(K,T)
            info[:K,:K]+=(b.z.T*v)@b.z
            info[:K,K:K+L]+=hz@b.weather
            info[:K,K+L:]+=hz[:,1:]
            info[K:K+L,K:K+L]+=b.weather.T@h@b.weather
            info[K:K+L,K+L:]+=b.weather.T@h[:,1:]
            info[K+L:,K+L:]+=h[1:,1:]
        info=np.triu(info)+np.triu(info,1).T
        return grad,info
    theta=np.zeros(dim)
    for it in range(70):
        g,H=evaluate(theta)
        # Floating-point certificate records raw and per-unit-flow scores separately.
        if np.linalg.norm(g)/total<2e-13:break
        step=pinvh(H,rtol=1e-13)@g
        theta+=step/max(1,np.max(np.abs(step))/2)
    if np.linalg.norm(g)/total>=1e-11:raise RuntimeError(('nonconvergence',np.linalg.norm(g)/total))
    stat=dict(n_rows=sum(b.n for b in blocks),n_positive=sum(b.positive for b in blocks),
        n_pairs=sum(len(b.mass) for b in blocks),n_dates=len(set(physical)),n_event_dates=T,
        flow_mass=total,gradient_l2_raw=np.linalg.norm(g),gradient_l2_per_flow=np.linalg.norm(g)/total,
        iterations=it+1,information_rank=np.linalg.matrix_rank(H),parameters=dim)
    if return_state:return theta,stat
    if not cluster: return theta[:K],stat
    IF=pinvh(H,rtol=1e-13)[:,:K]
    day,di=np.unique(physical,return_inverse=True)
    C=np.zeros((nu,len(day),K));parks=[];pair_diag=np.zeros(K)
    for b in blocks:
        q,p0,p1=b.parts(np.r_[0,theta[K+L:]],theta[:K+L])
        zIF=b.z@IF[:K]
        tIF=np.vstack((np.zeros((1,K)),IF[K+L:]))+b.weather@IF[K:K+L]
        prob=(1-q[:,None])*p0[b.group]+q[:,None]*p1[b.group]
        res=b.obs.toarray()-b.mass[:,None]*prob
        center=prob@tIF+q[:,None]*zIF
        park=np.zeros(K)
        for k in range(K):
            sc=res*(tIF[:,k]+zIF[:,k,None]*work-center[:,k,None])
            pair=sc.sum(1);park[k]=pair.sum();pair_diag[k]+=pair@pair
            if len(day)==T and np.array_equal(di,np.arange(T)):
                C[b.unit,:,k]+=sc
            else:
                for j,ix in enumerate(di): C[b.unit,ix,k]+=sc[:,j]
        parks.append(park)
    ud=(C*C).sum((0,1));unit=(C.sum(1)**2).sum(0);date=(C.sum(0)**2).sum(0)
    park=(np.asarray(parks)**2).sum(0)
    variances={'unit':unit,'date':date,'park':park,'unit_date':unit+date-ud,'unit_park':unit+park-pair_diag}
    rows=[]
    for k,label in enumerate(labels):
        record=dict(term=label,beta=theta[k],**stat)
        for kind,var in variances.items():
            se=np.sqrt(var[k]) if var[k]>=0 else np.nan
            record['se_'+kind]=se
            record['p_'+kind]=2*norm.sf(abs(theta[k])/se) if se>0 else np.nan
            record['lo_'+kind]=theta[k]-1.959963984540054*se
            record['hi_'+kind]=theta[k]+1.959963984540054*se
        rows.append(record)
    return rows

