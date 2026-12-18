from base import *
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from style_lock import apply_style,finish
apply_style()
def draw():
 g=pd.read_csv(next(Path('tables').glob('T422_5*')))
 z=json.loads(Path('audit/sensitivity.json').read_text())
 model=json.loads(Path('V2_FLAGSHIP_ECONOMETRIC_MASTER.json').read_text('utf8'))['models']
 W,H=159.2,148
 f=plt.figure(figsize=(W/25.4,H/25.4))
 ink='#1F303B';teal='#17675F';rust='#AC442A';gray='#DBE1E3'
 def text(x,y,s,size=8,b=False,color=ink,ha='left'):
  f.text(x/W,1-y/H,s,fontsize=size,weight='bold' if b else 'normal',color=color,ha=ha,va='center')
 def ax(x,y,w,h):return f.add_axes([x/W,1-(y+h)/H,w/W,h/H])
 text(3,5,'a',11.5,True);text(10,5,'Outer-area surplus ratio by travel-time price',10,True)
 for x,col,label in zip([11,51,111],[rust,gray,teal],['Below parity','95% interval includes 1','Above parity']):
  f.add_artist(Rectangle((x/W,1-13.6/H),4/W,3.3/H,transform=f.transFigure,color=col))
  text(x+6,12,label)
 for j,city in enumerate(['shanghai','beijing']):
  d=g[g.city==city]
  x=15+j*75
  a=ax(x,24,63,43)
  text(x,19,city.title(),9,True)
  text(x+63,19,'%.3f  →  %.3f'%(d.iloc[0].ratio,d.iloc[314].ratio),8,True,ha='right')
  for row in d.itertuples():
   col={'SIG_BELOW_PARITY':rust,'SIG_ABOVE_PARITY':teal,'INDETERMINATE_ZONE':gray}[row.zone]
   a.add_patch(Rectangle((row.k_vot-.025,row.eta-.025),.05,.05,facecolor=col,edgecolor=col,lw=.25))
  a.set(xlim=(-.025,1.025),ylim=(-.025,.775),xticks=[0,.25,.5,.75,1],yticks=[0,.25,.50,.75])
  a.tick_params(length=2,pad=2)
  if j==0:a.set_ylabel('Price elasticity, η',labelpad=2)
  for pos in [(0,0),(1,.7)]:
   a.plot(*pos,'o',mec=ink,mfc='white',ms=4,mew=1)
  text(x+31.5,78,'Wage fraction, k',8.5,ha='center')
  share=d.zone.value_counts(normalize=True)
  text(x+31.5,85,'%.2f%% below   ·   %.2f%% uncertain   ·   %.2f%% above'%tuple(100*share.get(k,0) for k in ['SIG_BELOW_PARITY','INDETERMINATE_ZONE','SIG_ABOVE_PARITY']),7.6,ha='center')
 f.add_artist(plt.Line2D([.02,.98],[1-91/H]*2,transform=f.transFigure,color='#BBC5C6',lw=.65))
 text(3,97,'b',11.5,True);text(10,97,'Working weekends and intermediate breaks',10,True)
 text(5,106,'Beijing pocket parks (log points)',8.5,True)
 text(93,106,'Ecological-to-pocket growth gap (pp)',8.5,True)
 a=ax(34,111,40,21)
 a.axvline(0,color='#657279',ls='--',lw=.85)
 for i,(label,r,color) in enumerate([('Interaction',model['beijing/matched/cbd']['coefficients']['work_x_outer_low'],rust),('Group total',z['total'],ink)]):
  y=1-i
  text(5,116.25+i*10.5,label)
  a.errorbar(r['beta'],y,xerr=[[r['beta']-r['ci_low']],[r['ci_high']-r['beta']]],fmt='o',color=color,capsize=3,lw=1.4,ms=4)
  text(76,116.25+i*10.5,'%.3f'%r['beta'],8,True,color)
 a.set(xlim=(-.40,.10),ylim=(-.5,1.5),yticks=[],xticks=[-.4,-.2,0,.1])
 a.spines['left'].set_visible(False)
 a=ax(116,111,37,21)
 for i,city in enumerate(['beijing','shanghai']):
  v=z[city+'_gap'];a.barh(1-i,v,height=.54,color=rust)
  text(93,116.25+i*10.5,city.title())
  a.text(-.7,1-i,'%.2f'%v,ha='right',va='center',weight='bold',color='white')
 a.set(xlim=(-15,0),ylim=(-.5,1.5),yticks=[],xticks=[-15,-10,-5,0])
 a.spines['left'].set_visible(False)
 text(5,144,'Whiskers show 95% intervals.',7.8)
 text(93,144,'Low income minus reference group',7.8)
 return f
if __name__=='__main__':
 f=draw();finish(f);Path('figures').mkdir(exist_ok=True)
 for ext in ['pdf','png']:f.savefig('figures/Figure6.'+ext,dpi=600,metadata={'Creator':'Chenchen Wang'})

