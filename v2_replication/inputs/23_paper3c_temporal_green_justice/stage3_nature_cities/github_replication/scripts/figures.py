"""Render the four figures from the distributed summary tables and map geometries."""
from functools import lru_cache
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
import shapely as sh

from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "derived_data"
NAMES = ['Fig1_SixBaseline_Lorenz_and_RingShift','Fig2_Spatial_Bivariate_RankReversal_Atlas',
         'Fig3_Spatiotemporal_OD_Flow_Reallocation_Map','Fig4_QuasiExperimental_PPML_and_Subdaily_Mechanism']
W = 159.2
INK, MUTED, RULE = '#20363b','#536a70','#d9e1e0'
TEAL, RUST, GOLD = '#087775','#b4492c','#9a6014'
CITIES = ('beijing','shanghai')
PAL = np.array(['#f0eeeb','#d9b3b2','#bd798c','#b0d6cd','#a8b5bd','#936e94','#66b6a6','#6595a3','#54577e'])
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'xtick.labelsize':8.5,'ytick.labelsize':8.5,
    'axes.labelsize':8.5,'pdf.fonttype':42,'pdf.compression':9,'axes.spines.top':False,'axes.spines.right':False,
    'axes.edgecolor':MUTED,'axes.linewidth':.55,'xtick.color':MUTED,'ytick.color':MUTED,'text.color':INK,
    'axes.labelcolor':INK,'xtick.major.width':.5,'ytick.major.width':.5,'xtick.major.size':2.3,
    'ytick.major.size':2.3,'figure.facecolor':'white','savefig.facecolor':'white','savefig.bbox':None})
def sheet(h):
    f = plt.figure(figsize=(W/25.4,h/25.4))
    f.height_mm=h
    return f
def box(f,x,y,w,h):
    return f.add_axes([x/W,1-(y+h)/f.height_mm,w/W,h/f.height_mm])
def text(f,x,y,s,size=8.5,color=INK,weight='normal',**kw):
    f.text(x/W,1-y/f.height_mm,s,fontsize=size,color=color,weight=weight,va='center',**kw)
def heading(f,y,letter,s,x=4):
    text(f,x,y,letter,12,weight='bold')
    text(f,x+7,y,s,10.5,weight='bold')
def rule(f,y):
    f.add_artist(Line2D([4/W,(W-4)/W],[1-y/f.height_mm]*2,transform=f.transFigure,lw=.55,color=RULE))
def read(name):
    return pd.read_csv(DATA/name,float_precision='round_trip')
def grid(a):
    a.set_axisbelow(True)
    a.grid(axis='y',lw=.45,color=RULE)
def key(f,x,y,s,col):
    text(f,x,y,s,8.5,col,'bold')
def citywide(name):
    return read(name).query("comparison=='defined_baseline' and spatial_group=='citywide' and ((city=='beijing' and cohort=='active') or (city=='shanghai' and cohort=='all'))")
def fig1(v):
    f=sheet(213)
    heading(f,6,'a','Inequality across six green-exposure baselines')
    text(f,11,14,'B3 to B5: change in Gini / outer-rail reversal rate')
    ledger=citywide('inequality.csv')
    rev=citywide('reversals.csv').query("source=='B3' and target=='B5'").set_index('city')
    a=box(f,20,28,133,27)
    x=np.arange(6)
    for i,(city,col) in enumerate(zip(CITIES,(TEAL,RUST))):
        d=ledger[ledger.city==city].set_index('baseline').loc[[f'B{i}' for i in range(1,7)]]
        key(f,11+i*74,21,f'{city.title()}   {d.gini.B5-d.gini.B3:+.3f} / {rev.loc[city,"either_share_eligible"]:.1%}',col)
        xx=x+(i-.5)*.15
        if v=='A': a.vlines(xx,.3,d.gini,color=col,lw=.7,alpha=.28)
        a.errorbar(xx,d.gini,[d.gini-d.gini_low,d.gini_high-d.gini],color=col,ls=('-' if v!='A' else 'none'),
                   lw=1.15,marker=('o','D')[i],ms=3.4,capsize=2,mfc='white' if i else col)
    a.set(ylim=(.3,1.02),ylabel='Weighted Gini',yticks=[.4,.6,.8,1])
    a.set_xticks(x,['B1 Local','B2 Walk','B3 All','B4 Filtered','B5 Rest','B6 Mixed'])
    grid(a)
    text(f,11,66,'Intervals show the 95% unit-bootstrap range.')
    rule(f,71)
    heading(f,77,'b','Rest-day leisure concentrates exposure')
    for j,(s,c) in enumerate(zip(['B1  Static local','B3  All-day mobility','B5  Rest-day leisure'],[MUTED,TEAL,RUST])):
        key(f,[11,56,105][j],84,s,c)
    curves=read('curves.csv')
    for i,city in enumerate(CITIES):
        a=box(f,18+i*76,96,55,31)
        text(f,18+i*76,91,city.title(),weight='bold')
        d=curves.query("record_type=='lorenz' and city==@city").pivot(index='cumulative_population_share',columns='baseline',values='cumulative_green_exposure_share')
        a.plot([0,1],[0,1],color=RULE,lw=.8)
        a.fill_between(d.index,d.B3,d.B5,color=('#ddbd92' if v=='C' else '#a5ccc3'),alpha=.65,lw=0)
        for k,ls,col in [('B1',':',MUTED),('B3','-',TEAL),('B5','--',RUST)]:
            a.plot(d.index,d[k],ls=ls,color=col,lw=1.2)
        a.set(xlim=(0,1),ylim=(0,1),xticks=[0,.5,1],yticks=[0,.5,1],xlabel='Population share')
        a.set_xticklabels(['0','0.5','1'])
        a.set_yticklabels(['0','0.5','1'])
        if i==0:a.set_ylabel('Exposure share')
    rule(f,143)
    heading(f,150,'c','Mean percentile shift from all visits to rest-day leisure')
    text(f,11,157,'Open circle = B3     Arrowhead = B5')
    d=curves.query("record_type=='rank_shift'")
    names=['Core ≤5 km','Inner 5–12 km','Outer 12–25 km','Exurban >25 km','Outer rail']
    vertical=v=='C'
    a=box(f,19 if vertical else 35,166,131 if vertical else 76,26)
    if vertical:
        a.set(ylim=(10,72),ylabel='Mean rank',yticks=[20,40,60])
        a.set_xticks(range(5),['Core','Inner','Outer','Exurban','Outer rail'])
    else:
        a.set(xlim=(10,73),ylim=(4.6,-.6),xticks=[10,30,50,70],xlabel='Population-weighted percentile')
        a.set_yticks(range(5),names)
    for i,(city,col) in enumerate(zip(CITIES,(TEAL,RUST))):
        sub=d[d.city==city]
        if not vertical:key(f,118+i*20,160,('Δ BJ','Δ SH')[i],col)
        for j,row in enumerate(sub.itertuples()):
            pos=j+(i-.5)*.44
            start,end=row.B3_mean_rank,row.B5_mean_rank
            xx,yy=([pos,pos],[start,end]) if vertical else ([start,end],[pos,pos])
            a.plot(xx,yy,color=col,lw=1.3)
            a.plot(xx[0],yy[0],'o',mfc='white',mec=col,ms=3.5)
            mark=('^' if end>start else 'v') if vertical else ('>' if end>start else '<')
            a.plot(xx[1],yy[1],marker=mark,color=col,ms=4)
            if not vertical:text(f,118+i*20,166+(j+.6)*5,f'{end-start:+.1f}',color=col)
    text(f,8,208,'Outer rail: beyond 12 km from the centre and within 1.5 km of a rail station.')
    return f


HEX_FILE = DATA / 'fig2_hexbin_and_radial.csv'
OD_FILE = DATA / 'fig3_od_rays_and_strips.csv'
RADIAL = ['12–16','16–22','22–30','>30']
BANDS = ['<2','2–5','5–10','10–20','>20']
from matplotlib.collections import LineCollection,PatchCollection
from matplotlib.colors import LinearSegmentedColormap,Normalize,to_rgba
from matplotlib.patches import PathPatch,Rectangle,Circle,Polygon
from matplotlib.path import Path
from matplotlib.lines import Line2D
from shapely.plotting import patch_from_polygon

M_INK='#17212A'; M_MUTED='#4B5563'; WATER='#DCEBF7'; HAIR='#D1D5DB'
CRIMSON='#9E1B32'; BLUE='#0D6E7A'; IVORY='#F7F5F0'
PALETTE=LinearSegmentedColormap.from_list('rank',[CRIMSON,IVORY,BLUE],N=513)
NORM=Normalize(-50,50,clip=True)
FLOW=[('#C83E2B','#7F1D1D'),('#0F6B7A','#0A3D52')]
# Each named neighbourhood uses a geocoded point from the frozen OSM station registry.
STATIONS={
 'beijing':{'CBD':'n5430522453','Zhongguancun':'n7861046851','Huilongguan':'n5441470420',
            'Tongzhou':'n5444674048','Fangshan':'n5430390454','Financial St.':'n9920410920','Wangjing':'n3369356931'},
 'shanghai':{'Lujiazui':'w264721081,n9381985702','Minhang':'n7168565706','Songjiang':'n5306402942',
             'Jiading':'w102787029','Baoshan':'w97653687','Xujiahui':'n471013952,n5314277877,n2448270636'}}
ATLAS_LABELS={
 'beijing':{'CBD':(.66,.60),'Zhongguancun':(.15,.59),'Huilongguan':(.42,.86),'Tongzhou':(.83,.39),'Fangshan':(.24,.21)},
 'shanghai':{'Lujiazui':(.67,.59),'Minhang':(.42,.23),'Songjiang':(.28,.17),'Jiading':(.15,.83),'Baoshan':(.61,.86)}}
# Map labels use the historical roster names where names have changed.
HUBS={'a2':[('872','昌平新城滨河森林公园','Changping New Town\nRiverside Forest Park'),('362','百望山森林公园','Baiwangshan\nForest Park'),('483','千灵山公园','Qianlingshan Park')],
      'b2':[('271park','人民公园',"People’s Park"),('358park','大宁灵石公园','Daning Park'),('387park','顾村公园','Gucun Park'),('315park','鲁迅公园','Lu Xun Park')]}
LABEL_POS={'a1':{'CBD':(.70,.32),'Financial St.':(.20,.30),'Zhongguancun':(.19,.64),'Wangjing':(.61,.62)},
           'a2':[(.51,.85),(.43,.65),(.25,.24)],
           'b1':{'People’s Sq.':(.37,.69),'Lujiazui':(.77,.58),'Xujiahui':(.42,.31)},
           'b2':[(.62,.29),(.27,.43),(.27,.74),(.70,.65)]}

def pieces(geom,types):
    if geom.is_empty:return
    if geom.geom_type in types:yield geom
    elif hasattr(geom,'geoms'):
        for part in geom.geoms:yield from pieces(part,types)

def polygons(geom):
    return list(pieces(geom,('Polygon',)))

def polygon_layer(ax,geom,color,z):
    ps=[patch_from_polygon(g) for g in polygons(geom)]
    if ps:ax.add_collection(PatchCollection(ps,facecolor=color,edgecolor='none',zorder=z))

def strokes(ax,geom,color,width,z,alpha=1):
    seg=[np.asarray(g.coords) for g in pieces(geom,('LineString','LinearRing'))]
    if seg:ax.add_collection(LineCollection(seg,colors=color,linewidths=width,alpha=alpha,zorder=z))

@lru_cache(None)
def features(city):
    def geoms(kind):
        vals=pd.read_csv(DATA/f'{city}_{kind}_km.csv')['geometry_wkb_hex']
        return np.array([sh.from_wkb(bytes.fromhex(s)) for s in vals],dtype=object)
    ds=geoms('districts')
    mun=sh.union_all(ds)
    w=geoms('water')[0]
    rail=geoms('rail')
    rivers=geoms('rivers')
    return mun,sh.union_all(sh.boundary(ds)),w,sh.union_all(rail),sh.union_all(rivers)

@lru_cache(None)
def context(city,frame):
    bbox=sh.box(*frame)
    mun,ds,water,rail,rivers=features(city)
    # Keep only the true municipal border in the stroke layer, excluding the frame edge.
    return [sh.simplify(g.intersection(bbox),.024,preserve_topology=True)
            for g in (mun,mun.boundary,ds,water,rail,rivers)]

def basemap(f,rect,city,frame,atlas=False):
    a=box(f,*rect)
    a.set(xlim=(frame[0],frame[2]),ylim=(frame[1],frame[3]),aspect='equal')
    a.set_axis_off()
    land,border,district,water,rail,rivers=context(city,frame)
    polygon_layer(a,land,'#F4F4F2' if atlas else '#F3F4F6',0)
    polygon_layer(a,water,WATER,2)
    strokes(a,rivers,WATER,.42,2.1)
    if not atlas:strokes(a,district,HAIR,.30,2.2)
    strokes(a,border,'#4B5563' if atlas else '#ADB3B9',.45 if atlas else .32,2.3)
    strokes(a,rail,'#1F2937' if atlas else HAIR,.55 if atlas else .30,3,.8 if atlas else .9)
    return a

def furniture(a,frame,atlas):
    xmin,ymin,xmax,ymax=frame; width=xmax-xmin; height=ymax-ymin
    x=xmin+.060*width;y=ymin+.060*height
    length=10 if atlas else 20
    a.plot([x,x+length],[y,y],lw=2.3,color='#101010',solid_capstyle='butt',zorder=9)
    a.annotate(f'{length} km',(x+.5*length,y),xytext=(0,2.9),textcoords='offset points',ha='center',
               va='bottom',fontsize=6.5,color=M_INK,zorder=10,bbox=dict(fc='white',ec='none',pad=.35,alpha=.9))
    a.add_patch(Polygon([[.943,.868],[.925,.824],[.943,.835],[.961,.824]],transform=a.transAxes,
                        closed=True,facecolor=M_INK,edgecolor='white',lw=.35,zorder=9))
    a.text(.943,.882,'N',transform=a.transAxes,ha='center',fontsize=6.5,color=M_INK,zorder=10)

@lru_cache(None)
def stations(city):
    d=pd.read_csv(DATA/'landmark_points_km.csv',float_precision='round_trip')
    d=d[d.city==city]
    return {r.name:(r.x_km,r.y_km) for r in d.itertuples()}

def label(a,name,xy,pos,park=False):
    a.annotate(name,xy=xy,xytext=pos,textcoords='axes fraction',ha='center',va='center',
               fontsize=6.6,linespacing=1.65,color=M_INK,zorder=12,
               bbox=dict(boxstyle='round,pad=.13',fc='white',ec='none',alpha=.91),
               arrowprops=dict(arrowstyle='-',color=M_INK,lw=.55,shrinkA=1,shrinkB=1,
                               connectionstyle='arc3,rad=0'))
    if not park:a.scatter(*xy,s=7,facecolor=M_INK,edgecolor='white',linewidth=.45,zorder=10)

@lru_cache(None)
def hexmap(city):
    d=pd.read_csv(HEX_FILE).query("city==@city and record_type=='hex'")
    d=d[d.displayed_area_km2>0]
    patches=[];colors=[]
    for wkb,v in zip(d.display_wkb_hex_km,d.delta_rank_pp):
        for p in polygons(sh.from_wkb(bytes.fromhex(wkb))):
            patches.append(patch_from_polygon(p));colors.append(PALETTE(NORM(v)))
    return patches,colors

def atlas_map(f,rect,city,v):
    L=36 if city=='beijing' else 34
    frame=(-L,-L,L,L)
    a=basemap(f,rect,city,frame,True)
    pp,cc=hexmap(city)
    a.add_collection(PatchCollection(pp,facecolor=cc,edgecolor='white' if v!='C' else 'none',
                                     linewidth=.12 if v!='C' else 0,zorder=1.5))
    a.add_patch(Circle((0,0),12,fill=False,edgecolor='#293138',lw=.63,linestyle=(0,(3,2.4)),zorder=4))
    a.scatter(0,0,s=18,facecolor='white',edgecolor=M_INK,linewidth=.8,zorder=9)
    a.scatter(0,0,s=4,facecolor=M_INK,edgecolor='none',zorder=10)
    for name,pos in ATLAS_LABELS[city].items():label(a,name,stations(city)[name],pos)
    furniture(a,frame,True)

def keybar(f,x,y,w):
    text(f,x+w/2,y,'Δ Rank = B5 − B3, percentile points',8.2,M_INK,'bold',ha='center')
    a=box(f,x,y+3,w,2.6)
    a.set(xlim=(-50,50),ylim=(0,1));a.set_axis_off()
    for k in range(256):
        a.add_patch(Rectangle((-50+k*100/256,0),100/256+.22,1,
                              fc=PALETTE((k+.5)/256),ec='none'))
    for t in [-50,-25,0,25,50]:
        text(f,x+(t+50)*w/100,y+8.2,('≤−50' if t==-50 else '≥+50' if t==50 else '−25' if t==-25 else f'+{t}' if t>0 else '0'),7.2,M_INK,ha='center')

def context_key(f,y):
    a=box(f,5,y-1.6,4,3.2);a.set_axis_off()
    a.scatter(.5,.5,s=17,facecolor='white',edgecolor=M_INK,lw=.75);a.scatter(.5,.5,s=3,color=M_INK)
    text(f,10,y,'City centre',7,M_INK)
    for x,style,name in [(33,'--','12 km ring'),(60,'-','Rail track')]:
        a=box(f,x,y-1.2,5,2.4);a.set_axis_off()
        a.plot([0,1],[.5,.5],style,color=M_INK,lw=.75)
        text(f,x+6.5,y,name,7,M_INK)
    for x,col,name in [(86,WATER,'Water'),(107,'#F4F4F2','No sampled units')]:
        a=box(f,x,y-1.2,4,2.4);a.set_axis_off();a.add_patch(Rectangle((0,0),1,1,fc=col,ec='#B6B9BC',lw=.35))
        text(f,x+5.5,y,name,7,M_INK)

def mini_profile(f,x,y,w,city,v):
    d=pd.read_csv(HEX_FILE).query('city==@city')
    total=d.query("record_type=='corridor_total'").iloc[0]
    text(f,x,y,'B5 · eligible origins' if v=='B' else city.title(),9.3,M_INK,'bold')
    text(f,x,y+5.2,f'{int(total.b5_reversals):,} / {int(total.eligible_units):,}  ({100*total.b5_reversal_share:.1f}%)',8.6,CRIMSON,'bold')
    z=d.query("record_type=='radial_band'").set_index('radial_band_km')
    for k,band in enumerate(RADIAL):
        row=z.loc[band]; yy=y+12.3+6*k
        text(f,x,yy,band+' km',7.3,M_MUTED)
        a=box(f,x+16,yy-1.55,w-32,3.1)
        a.set(xlim=(0,60),ylim=(0,1));a.set_axis_off()
        val=100*row.b5_reversal_share
        if v=='C':
            a.plot([0,60],[.5,.5],color='#DFE3E4',lw=1)
            a.plot([0,val],[.5,.5],color=CRIMSON,lw=1.8);a.scatter(val,.5,s=12,color=CRIMSON)
        else:
            a.barh(.5,60,height=.78,color='#EDEBE8')
            a.barh(.5,val,height=.78,color=CRIMSON)
        text(f,x+w-.8,yy,f'{val:.1f}%',7.2,M_INK,ha='right')
    text(f,x,y+37.8,f'B6 reversal share   {100*total.b6_reversal_share:.1f}%',7.9,M_INK,'bold')

def fig2(v):
    if v=='B':
        f=sheet(207)
        for i,city in enumerate(CITIES):
            y=4+i*89
            heading(f,y,'ab'[i],city.title())
            atlas_map(f,(3,y+5,78,78),city,v)
            text(f,87,y+12,'Outer-rail rank reversals',9,M_INK,'bold')
            mini_profile(f,87,y+22,67,city,v)
        rule(f,177);keybar(f,43,183,73);context_key(f,200)
    else:
        f=sheet(165)
        for i,city in enumerate(CITIES):
            x=3+i*78
            heading(f,4,'ab'[i],city.title(),x)
            atlas_map(f,(x,9,75,75),city,v)
        context_key(f,89);keybar(f,45,98,69)
        rule(f,110);heading(f,116,'c','B5 rank reversals along outer rail corridors')
        for i,city in enumerate(CITIES):mini_profile(f,5+i*78,122,70,city,v)
    return f

def mapframe(panel,v):
    # Each frame contains both endpoints of every ranked edge.
    if panel.startswith('a'):
        if v=='B' and panel=='a1': return (-34,-47,70,57)
        return (-44,-49,83,78)
    if v=='B' and panel=='b1':return (-64,-61,65,68)
    return (-68,-63,64,69)

def draw_web(f,rect,d,panel,v):
    city=d.city.iat[0];frame=mapframe(panel,v)
    a=basemap(f,rect,city,frame)
    warm=panel.endswith('1');lo,hi=FLOW[0 if warm else 1]
    d=d.sort_values('ray_rank',ascending=False)
    orig=d[['origin_x_km','origin_y_km']].to_numpy()
    end=d[['park_x_km','park_y_km']].to_numpy()
    xy=np.vstack((orig,end))
    assert (xy.min(axis=0)>=[frame[0],frame[1]]).all() and (xy.max(axis=0)<=[frame[2],frame[3]]).all()
    delta=end-orig; strength=np.log1p(d.flow_per_day.abs().to_numpy())
    strength=(strength-strength.min())/(strength.max()-strength.min())
    perp=np.column_stack((-delta[:,1],delta[:,0]))
    bend={'A':.045,'B':.075,'C':.026}[v]
    ctr=(end+orig)/2+perp*bend
    dark=np.array(to_rgba(hi)[:3]);light=np.array(to_rgba(lo)[:3])
    for k in range(len(d)):
        t=strength[k]**{'A':.66,'B':.48,'C':.8}[v]
        ink=light+(dark-light)*t
        path=Path([orig[k],ctr[k],end[k]],[Path.MOVETO,Path.CURVE3,Path.CURVE3])
        opacity={'A':.13,'B':.19,'C':.10}[v]
        a.add_patch(PathPatch(path,fill=False,color=ink,lw=.22+.63*t,
                    alpha=opacity+(.45-opacity)*t,capstyle='round',zorder=5))
    hubs=d.drop_duplicates('park_id')
    if panel=='a2':hubs=hubs[hubs.park_total_per_day<0]
    if panel=='a1':hubs=hubs[hubs.park_total_per_day>0]
    scale=np.sqrt(hubs.park_total_per_day.abs()/hubs.park_total_per_day.abs().max())
    a.scatter(hubs.park_x_km,hubs.park_y_km,s=2.2+16*scale,facecolor=hi,edgecolor='white',linewidth=.52,zorder=7)
    if panel in HUBS:
        for (pid,source,name),pos in zip(HUBS[panel],LABEL_POS[panel]):
            match=hubs[hubs.park_source_name==source]
            assert len(match)==1 and str(match.park_id.iat[0]).removesuffix('.0')==pid
            row=match.iloc[0];label(a,name,(row.park_x_km,row.park_y_km),pos,True)
    else:
        for name,pos in LABEL_POS[panel].items():label(a,name,stations(city)[name],pos)
    furniture(a,frame,False)

STRIP_COLORS=['#E4E7E8','#B9C2C4','#89999C','#596B70','#293C43']
def strip(f,x,y,w,d,v):
    a=box(f,x,y,w,4.2);a.set(xlim=(0,1),ylim=(0,1));a.set_axis_off()
    offset=0
    for color,part in zip(STRIP_COLORS,d.set_index('distance_band_km').loc[BANDS].share):
        a.add_patch(Rectangle((offset,0),part,1,fc=color,ec='white',lw=.35))
        offset+=part
    assert np.isclose(offset,1)
    for i,(band,part) in enumerate(zip(BANDS,d.set_index('distance_band_km').loc[BANDS].share)):
        if v=='C':continue
        key=box(f,x+i*w/5+.6,y+6.2,2.2,2.2);key.set_axis_off();key.add_patch(Rectangle((0,0),1,1,fc=STRIP_COLORS[i]))
        text(f,x+(i+.56)*w/5,y+7.2,f'{part*100:.1f}%',6.6,M_INK,ha='center')

def legend(f,y):
    text(f,4,y,'Distance (km)',7.3,M_INK,'bold')
    for i,(band,col) in enumerate(zip(BANDS,STRIP_COLORS)):
        x=33+i*24.5
        a=box(f,x,y-1.3,4,2.6);a.set_axis_off();a.add_patch(Rectangle((0,0),1,1,fc=col))
        text(f,x+5.4,y,band,7.1,M_INK)

def fig3(v):
    f=sheet(228.5)
    d=pd.read_csv(OD_FILE,dtype={'park_id':str})
    ref=read('subdaily.csv').query("segment=='evening'").set_index('regime')
    for i,(city,row) in enumerate(zip(CITIES,'ab')):
        y=3.5+105.0*i
        heading(f,y,row,'Beijing · Six matched make-up weekends' if i==0 else 'Shanghai · GreenMove commuter and leisure flows')
        for j in range(2):
            x=3.5+78.2*j
            panel=row+str(j+1)
            rays=d.query("record_type=='ray' and panel==@panel")
            if i==0:
                title=['Core pocket-park inflows','Pure ecological park losses'][j]
                val=rays.class_net_per_day.iat[0]
                sub=f'{val:+,.0f} visits/day'.replace('-','−')+' · workday − rest day'
            else:
                title=['Workday pocket parks','Rest-day large parks'][j]
                sub=['Noon + evening · commuter visits','Afternoon · non-commuter visits'][j]
            text(f,x+1,y+6.0,title,8.9,M_INK,'bold')
            text(f,x+1,y+10.6,sub,7.05,FLOW[j][1])
            draw_web(f,(x,y+14.1,74,74),rays,panel,v)
            strips=d.query("record_type=='strip' and scope=='all_signed_dyads' and panel==@panel")
            strip(f,x,y+89.8,74,strips,v)
        if i==0:
            rule(f,104.2)
    legend(f,211.6)
    rule(f,216.2)
    event=ref.loc['adjusted_workday','commuter_share']*100
    ctrl=ref.loc['matched_rest','commuter_share']*100
    text(f,4,220.6,'26 Jan · Make-up Sunday evening',8.6,M_INK,'bold')
    text(f,4,225.0,'Citywide commuter share',7,M_MUTED)
    text(f,91,222.5,f'{ctrl:.1f}% matched   →   {event:.1f}% event',8,M_INK,ha='center')
    text(f,152.5,222.5,f'+{event-ctrl:.2f} pp',10.1,BLUE,'bold',ha='right')
    return f


def fig4(v):
    f=sheet(212)
    heading(f,6,'a','Beijing  |  Park visits across six make-up weekends')
    key(f,10,14,'H1  Work × rail × core pocket',RUST)
    key(f,82,14,'H2  Rest × rail × ecological',TEAL)
    a=box(f,20,22,132,33)
    d=read('beijing_models.csv').query("panel=='balanced' and ecology=='is_pure_eco_park'")
    events=sorted(x for x in d.design.unique() if x.startswith('event_'))
    fake=read('placebos.csv')
    assert len(events)==6 and len(fake)==200
    for j,(term,col) in enumerate([('work_E_core',RUST),('rest_E_eco',TEAL)]):
        r=d[d.term==term].set_index('design').loc[['pooled',*events]]
        mid,lo,hi=[100*np.expm1(r[k]) for k in ['beta','lo_unit_date','hi_unit_date']]
        x=np.arange(7)+(j-.5)*.25
        a.errorbar(x,mid,[mid-lo,hi-mid],fmt=('o','D')[j],ms=3.3,lw=.9,color=col,capsize=1.8)
        if v=='B':a.axvspan(-.45,.45,color='#eeeeea',lw=0,zorder=-2,alpha=.55)
        if v=='C':a.plot(x,mid,color=col,alpha=.45,lw=.7)
        xp=7+(j-.5)*.37
        yy=100*np.expm1(fake[term])
        a.scatter(xp+np.random.default_rng(46+j).uniform(-.10,.10,len(yy)),yy,s=2.3,color=col,alpha=.4,lw=0)
    a.set_xticks(range(8),['Pooled',*[pd.Timestamp(x[6:]).strftime('%d %b').lstrip('0') for x in events],'Placebo'])
    grid(a)
    a.axhline(0,color=MUTED,lw=.7)
    a.set_ylabel('Change per IQR (%)')
    text(f,10,66,'Intervals: unit/date-clustered 95% CI. Dots at right: 200 conditional permutations.')
    rule(f,72)
    heading(f,78,'b','Distance to ecological parks on rest days versus make-up days')
    h=read('travel.csv').query("event=='pooled'")
    pos=np.arange(len(h))
    if v=='C':
        a=box(f,20,88,132,29)
        a.errorbar(pos,h.rest_minus_work_km,[h.rest_minus_work_km-h.ci_low,h.ci_high-h.rest_minus_work_km],
                   fmt='o',ms=4,color=TEAL,capsize=2)
        a.set_xticks(pos,['Citywide','Outer rail','Zero supply','With supply','Q4 deficit'])
        a.set_ylabel('Difference (km)')
        a.axhline(0,color=MUTED,lw=.7,ls='--')
    else:
        a=box(f,54,86,94,32)
        a.errorbar(h.rest_minus_work_km,pos,xerr=[h.rest_minus_work_km-h.ci_low,h.ci_high-h.rest_minus_work_km],
                   fmt='o',ms=4,color=TEAL,capsize=2)
        a.set_yticks(pos,['Citywide','Outer rail','Zero walkable supply','Walkable supply','Top-quartile deficit'])
        a.invert_yaxis()
        a.axvline(0,color=MUTED,lw=.7,ls='--')
        a.set_xlabel('Rest day − make-up workday (km)')
    text(f,10,134,'Points show matched differences with 95% unit-bootstrap intervals.')
    rule(f,140)
    heading(f,146,'c','Shanghai GreenMove  |  Subdaily visits and PPML contrasts')
    text(f,10,154,'Pocket commuter',color=RUST,weight='bold')
    text(f,48,154,'Large-park non-commuter',color=TEAL,weight='bold')
    text(f,105,154,'Core-pocket slope gap',weight='bold')
    a=box(f,18,163,67,27)
    b=box(f,106,163,45,27)
    s=read('subdaily.csv')
    coefficients=read('shanghai_models.csv').query("term=='work_core'")
    seg=['morning','noon','afternoon','evening']
    periods=['regular_workday','rest_day','adjusted_workday']
    for j,reg in enumerate(periods):
        r=s[s.regime==reg].set_index('segment').loc[seg]
        x=np.arange(4)+(j-1)*.22
        if v=='B':
            a.vlines(x,r.pocket_commuter/1000,r.large_leisure/1000,color='#b7c2bd',lw=.8)
        if v=='A':
            for k,col in [('pocket_commuter',RUST),('large_leisure',TEAL)]:
                a.plot(x,r[k]/1000,color=col,alpha=.42,ls=('-','--',':')[j],lw=.65)
        for i,(col,k) in enumerate([(RUST,'pocket_commuter'),(TEAL,'large_leisure')]):
            a.plot(x+(i-.5)*.075,r[k]/1000,ls='none',marker=('o','s','^')[j],ms=3.5,color=col,mfc='white' if i else col)
    for j,(design,col) in enumerate([('regular',MUTED),('matched',GOLD)]):
        sub=coefficients.query('design==@design').pivot(index='segment',columns='outcome',values='beta').loc[seg]
        b.plot(range(4),sub.commuter-sub.noncommuter,color=col,ls=('-','--')[j],lw=1.2,marker=('o','s')[j],ms=3)
    for ax in (a,b):
        ax.set_xticks(range(4),['AM','Noon','PM','Eve'])
        grid(ax)
    a.set_ylabel('Visits/day (1,000s)')
    b.set_ylabel('Δ log slope')
    text(f,5,200,'○ Workday   □ Rest day   △ Make-up Sunday')
    text(f,96,200,'Regular',color=MUTED)
    text(f,119,200,'Matched Sundays',color=GOLD)
    text(f,5,207,'Slope gap = commuter minus non-commuter work × core-pocket coefficient.')
    return f


if __name__=='__main__':
    output=ROOT/'reproduced'
    output.mkdir(exist_ok=True)
    for number,(plot,layout) in enumerate(zip((fig1,fig2,fig3,fig4),'BAAB'),1):
        fig=plot(layout)
        fig.savefig(output/f'Fig{number}.pdf',metadata={'CreationDate':None,'ModDate':None,'Creator':'Urban mobility research','Producer':'Urban mobility research'})
        plt.close(fig)
