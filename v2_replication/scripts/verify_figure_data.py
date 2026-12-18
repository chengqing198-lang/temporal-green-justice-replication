from base import *
report={}
for src in sorted((project/'outputs/tables').glob('*.csv')):
 a=pd.read_csv(src)
 b=pd.read_csv(root/'tables'/src.name)
 pd.testing.assert_frame_equal(a,b,check_exact=False,atol=1e-10,rtol=1e-10)
 report[src.name]=len(a)
assert len(report)==6
for item in ['paired','sensitivity']:
 def values(f):
  x=json.loads(f.read_text('utf8'))
  return pd.json_normalize(x).T.to_dict()[0]
 a=values(project/'outputs'/(item+'.json'))
 b=values(root/'audit'/(item+'.json'))
 assert a.keys()==b.keys()
 for k in a:
  if isinstance(a[k],str) or a[k] is None or isinstance(a[k],list) and (not a[k] or isinstance(a[k][0],str)):assert a[k]==b[k]
  else:np.testing.assert_allclose(a[k],b[k],rtol=1e-10,atol=1e-10)
grid=pd.read_csv(next(Path('tables').glob('T422_5*')))
assert len(grid)==672 and grid.groupby('city').size().eq(336).all()
for prefix in ('','ring_'):
 assert np.array_equal(grid[prefix+'zone'],np.where(grid[prefix+'ci95_low']>1,'SIG_ABOVE_PARITY',np.where(grid[prefix+'ci95_high']<1,'SIG_BELOW_PARITY','INDETERMINATE_ZONE')))
assert (root/'figures/Figure6.pdf').stat().st_size>10000
dump('verification.json',dict(rows=report,paired_and_sensitivity_verified=True,passed=True))
