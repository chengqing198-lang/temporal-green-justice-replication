from base import *
import pyarrow.dataset as ds
from scipy.optimize import brentq
C=dict(OOP_PER_RT_KM=1.2,WAGE_CITY={'beijing':95,'shanghai':45},SPEED_KMH=20)
def unit_welfare(city):
 u=pd.read_parquet(extra/(city+'_flows.parquet'))
 u['weq']=1000*u.flow_per_day/u.population/json.loads((extra/'gamma.json').read_text())[city]
 return u
paired={}
etas=np.arange(16)/20
ks=np.arange(21)/20
rng=np.random.default_rng(20261217)
B=2000
def evaluate(u,city,scheme):
 # Origin contributions are affine in k. The draw-specific city deflator is applied after summation.
 n=len(u)
 pop=u.population.to_numpy()
 price=u.price.to_numpy()
 X=[pop,pop*price]
 for inc in ['High','Low']:
  g=pop*(u.income.eq(inc)&u.ring.isin(['suburban','exurban'])).to_numpy()
  X.extend([g,*((g*u.weq.to_numpy())[None,:]*price[None,:]**etas[:,None])])
 X=np.array(X).T.copy()
 idx=[np.arange(n)] if scheme=='city' else list(u.groupby('ring',observed=True).indices.values())
 out=[X.sum(axis=0,keepdims=True)]
 for start in range(0,B,50):
  weights=np.zeros((50,n))
  for pool in idx:
   draws=rng.integers(len(pool),size=(50,len(pool)))
   weights[:,pool]=np.bincount((draws+np.arange(50)[:,None]*len(pool)).ravel(),minlength=50*len(pool)).reshape(50,-1)
  out.append(weights@X)
 s=np.vstack(out)
 hp=s[:,1]/s[:,0]
 def parts(start):
  w=s[:,start+1:start+17]/s[:,start,None]
  return C['OOP_PER_RT_KM']*w[:,0,None],2*C['WAGE_CITY'][city]/C['SPEED_KMH']*w/hp[:,None]**etas
 h,H=parts(2);l,L=parts(19)
 def ratio(k):return (h+H*k)/(l+L*k)
 vals=np.stack([ratio(k) for k in ks],axis=-1)
 low,high=np.quantile(vals[1:],[.025,.975],axis=0)
 point=vals[0]
 expected=[1.475,2.038] if city=='beijing' else [.640,1.120]
 assert np.max(np.abs(np.array(expected)-point[[0,14],[0,20]]))<.002
 shift=vals[:,14,-1]-vals[:,0,0]
 paired[city+'_'+scheme]=[shift[0],*np.quantile(shift[1:],[.025,.975])]
 dump('audit/paired.json',paired)
 z=np.where(high<1,'SIG_BELOW_PARITY',np.where(low>1,'SIG_ABOVE_PARITY','INDETERMINATE_ZONE'))
 grid=pd.DataFrame(dict(city=city,eta=np.repeat(etas,21),k_vot=np.tile(ks,16),ratio=point.ravel(),ci95_low=low.ravel(),ci95_high=high.ravel(),zone=z.ravel()))
 rows=[]
 for i,e in enumerate(etas):
  row=dict(city=city,scheme=scheme,eta=e,B=B,seed=20261217,n_origins=n,grid_size=z.size,minimum_lower=low.min(),maximum_upper=high.max(),touches_parity=bool(((low<=1)&(high>=1)).any()))
  for label in ['SIG_BELOW_PARITY','INDETERMINATE_ZONE','SIG_ABOVE_PARITY']:
   row[label+'_n']=int((z==label).sum());row[label+'_pct']=100*row[label+'_n']/z.size
  for name,q,arr in [('lower',.025,low),('point',None,point),('upper',.975,high)]:
   def f(k):
    r=(h[:,0]+H[:,i]*k)/(l[:,0]+L[:,i]*k)
    return (np.quantile(r[1:],q) if q else r[0])-1
   roots=[brentq(f,x,y,xtol=1e-14) for x,y,u1,v1 in zip(ks,ks[1:],arr[i],arr[i,1:]) if (u1-1)*(v1-1)<=0]
   assert len(roots)<=1
   row['k_at_'+name+'_parity']=roots[0] if roots else np.nan
  rows.append(row)
 print(city,scheme,n,point[0,0],point[14,-1],np.unique(z,return_counts=True),low.min(),flush=True)
 return grid,rows
if __name__=='__main__':
 grids=[];summ=[]
 for city in ['beijing','shanghai']:
  u=unit_welfare(city)
  u.to_parquet(tmp/(city+'.parquet'))
  g,r=evaluate(u,city,'city');summ.extend(r)
  g2,r=evaluate(u,city,'ring');summ.extend(r)
  assert np.allclose(g.ratio,g2.ratio)
  grids.append(g.join(g2[['ci95_low','ci95_high','zone']].add_prefix('ring_')))
 save(pd.concat(grids),'5_vot_origin_cluster_bootstrap_grid')
 save(pd.DataFrame(summ),'6_vot_indeterminate_zone_summary')

