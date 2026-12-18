from bootstrap import *
from events import fe,models,fit,cross
# Independent check on individual replicated rows at two endpoints (no sufficient-statistic matrix).
grid=pd.read_csv(next(Path('tables').glob('T422_5*')))
rng=np.random.default_rng(20261217)
out={}
for city in ['beijing','shanghai']:
 u=pd.read_parquet(tmp/(city+'.parquet'))
 n=len(u)
 p0=u.price.to_numpy();pop=u.population.to_numpy();w=u.weq.to_numpy()
 group=np.select([u.ring.isin(['suburban','exurban']) & u.income.eq(inc) for inc in ['Low','High']],[1,2],default=0)
 for scheme in ['city','ring']:
  v=[]
  for start in range(0,B,50):
   samples=[rng.integers(n,size=(50,n))] if scheme=='city' else [ids[rng.integers(len(ids),size=(50,len(ids)))] for ids in u.groupby('ring',observed=True).indices.values()]
   for i in np.concatenate(samples,axis=1):
    price=p0[i];weight=pop[i];mean_price=np.average(price,weights=weight)
    kappa=C['OOP_PER_RT_KM']+2*C['WAGE_CITY'][city]*(price/mean_price)**.7/C['SPEED_KMH']
    m=[]
    for num in [1,2]:
     ok=group[i]==num
     m.append(np.average(np.stack([w[i][ok]*C['OOP_PER_RT_KM'],w[i][ok]*kappa[ok]]),axis=1,weights=weight[ok]))
    v.append(m[1]/m[0])
  q=np.quantile(v,[.025,.975],axis=0).T
  z=grid[(grid.city==city)&(((grid.eta==0)&(grid.k_vot==0))|((grid.eta==.7)&(grid.k_vot==1)))]
  diff=np.max(abs(q-z[['ring_'*(scheme=='ring')+'ci95_'+k for k in ['low','high']]].values))
  print(city,scheme,diff,flush=True)
  assert diff<1e-10
  out[city+'_'+scheme]=dict(endpoint_ci=q.tolist(),max_error=diff)
dump('audit/bootstrap_direct_check.json',out)
