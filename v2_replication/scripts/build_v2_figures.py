"""Render the ten editorial figures from the master and frozen vector geometries."""
import importlib.util
import json
import os
import shutil
import sys
from functools import lru_cache
from pathlib import Path
from build_v2_strict_fe_master import ROOT, OUT, PLOT, DER, FROZEN
os.environ['MPLCONFIGDIR'] = str(OUT/'mpl_cache')
os.environ['GDAL_DATA'] = str(Path(sys.executable).parent/'Library/share/gdal')
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, Normalize, TwoSlopeNorm
from matplotlib.patches import Rectangle, Circle
from matplotlib.collections import PatchCollection
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
import geopandas as gpd
import shapely as sh
from shapely.plotting import patch_from_polygon
from pyproj import Transformer
import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location('frozen_maps',FROZEN/'scripts/figures.py')
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
T,R,B,O,G,I,M = '#1B6B63','#C45A3B','#3B6E9C','#C88A2E','#7A8694','#222222','#49545F'
WHITE = '#FFFFFF'
WARM = '#F7F6F2'
RULE = '#D6DCDA'
DIV = LinearSegmentedColormap.from_list('holiday',[R,WARM,T],513)
SEA = LinearSegmentedColormap.from_list('positive',['#E7F1ED',T])
CLAY = LinearSegmentedColormap.from_list('carless',['#F8ECE4',R])
for attr,val in dict(M_INK=I,M_MUTED=M,INK=I,MUTED=M,RULE=RULE,TEAL=T,RUST=R,BLUE=T,CRIMSON=R,
                     PALETTE=LinearSegmentedColormap.from_list('rank',[R,WARM,T],513),FLOW=[(R,R),(T,T)],WATER='#DAE6EF',HAIR='#C5CECE',
                     STRIP_COLORS=['#E1E6E7','#B9C6CA',G,B,I]).items():
    setattr(old,attr,val)
for f in ['arial.ttf','arialbd.ttf']:
    font_manager.fontManager.addfont(str(Path(os.environ['WINDIR'])/'Fonts'/f))
mpl.rcParams.update({'font.family':'Arial','font.size':7,'pdf.fonttype':42,'pdf.compression':9,
    'axes.labelsize':7,'xtick.labelsize':6.6,'ytick.labelsize':6.6,'axes.linewidth':.65,
    'axes.edgecolor':M,'text.color':I,'axes.labelcolor':M,'xtick.color':M,'ytick.color':M,
    'axes.spines.top':False,'axes.spines.right':False,'savefig.bbox':None,'figure.facecolor':WHITE,
    'axes.facecolor':WHITE,'savefig.facecolor':WHITE,'axes.unicode_minus':True})
FIG = OUT/'figures'
CANONICAL_ATLAS = 'Fig3_Global_US_Chicago_Spatial_Atlas'
STONE, CREAM, OD_LAND = '#E1DED6', '#F5F3EC', '#FAF8F4'
US_LAND, WATER, OCEAN = '#F6F4ED', '#C8E0F0', '#D4E6F3'
SHORE, PRIMARY, SLATE = '#4F7492', '#1F2D3A', '#64748B'
NAMES = ['Fig1_China_Spatial_Hexbin_and_Baseline_Justice','Fig2_China_OD_Flow_Reallocation_Webs',
    *['fig3_map_candidates/Fig3_map_variant_'+v for v in ['B1','B2','B3']],
    'Fig4_Global_and_China_Duration_Law','Fig5_Transcontinental_Exclusion_and_Holiday_Crossover',
    'Fig6_Dual_Valuation_Reversal_and_Policy_Levers','ED_Fig1_US_382Metro_Extensive_vs_Daily_Mechanism',
    'ED_Fig2_China_Lorenz_Permutations_and_Diurnal']
sheet,box = old.sheet,old.box
master = json.loads((OUT/'V2_FLAGSHIP_ECONOMETRIC_MASTER.json').read_text('utf8'))
frozen = master['metadata']['frozen_china']


def txt(f,x,y,s,size=7,col=I,bold=False,ha='left'):
    old.text(f,x,y,s,size,col,'bold' if bold else 'normal',ha=ha)


def head(f,x,y,tag,title):
    txt(f,x,y,tag,11,I,True)
    txt(f,x+6,y,title,8.7,I,True)


def rule(f,y):
    old.rule(f,y)


def coef(model,term):
    return master['models'][model]['coefficients'][term]


def val(model,term):
    return coef(model,term)['beta']


def read(name):
    return pd.read_csv(PLOT/(name+'.csv'))


def grid(a,axis='y'):
    a.set_axisbelow(True)
    a.grid(axis=axis,color=RULE,lw=.4)


def legendline(a,x,y,lo,hi,col,marker='o',ls='-'):
    a.fill_between(x,lo,hi,color=col,alpha=.18,lw=0)
    a.plot(x,y,marker=marker,ms=3.2,lw=1.25,color=col,ls=ls)


def gini(f,rect):
    a=box(f,*rect)
    g=old.citywide('inequality.csv')
    for i,(city,color) in enumerate(zip(old.CITIES,[T,R])):
        s=g[g.city==city].set_index('baseline').loc[[f'B{k}' for k in range(1,7)]]
        legendline(a,np.arange(6)+(i-.5)*.08,s.gini,s.gini_low,s.gini_high,color,['o','s'][i])
    a.set(xticks=range(6),xticklabels=[f'B{i}' for i in range(1,7)],ylim=(.30,1.02),yticks=[.4,.6,.8,1.])
    grid(a)


def map_axes(f, rect, frame, background):
    a = box(f, *rect)
    xmin, ymin, xmax, ymax = frame
    a.set(xlim=(xmin, xmax), ylim=(ymin, ymax), aspect='equal',
          facecolor=background, xticks=[], yticks=[])
    for spine in a.spines.values():
        spine.set(visible=True, color=SLATE, linewidth=.60, zorder=20)
    a.set_autoscale_on(False)
    return a


@lru_cache(None)
def china_layers(city, frame, atlas):
    municipality, districts, water, rail, rivers = old.features(city)
    window = sh.box(*frame).buffer(.8, join_style='mitre')
    tolerance = .035 if atlas else .080  # km, below 0.05 mm at print size
    layers = [g.intersection(window).simplify(tolerance) for g in
              (municipality, municipality.boundary, districts, water, rail, rivers)]
    # Wide water bodies receive a full-strength shoreline. Keep narrow canals
    # pale enough to read the OD rays even in the dense delta drainage network.
    shore = layers[3].boundary
    broad_water = layers[3].buffer(-.22, quad_segs=2).buffer(.43, quad_segs=2)
    return *layers, shore.intersection(broad_water)


def china_basemap(f, rect, city, frame, atlas):
    a = map_axes(f, rect, frame, STONE)
    land, border, districts, water, rail, rivers, major_shore = china_layers(city, frame, atlas)
    old.polygon_layer(a, land, CREAM if atlas else OD_LAND, .5)
    # The frozen water/ocean coverage extends beyond all four edges of each window.
    old.polygon_layer(a, water, WATER, 2)
    old.strokes(a, water.boundary, SHORE, .55 if atlas else .60, 2.1, .57 if atlas else .34)
    old.strokes(a, major_shore, SHORE, .55 if atlas else .60, 2.15)
    old.strokes(a, rivers, '#8CB6D4', .55, 2.2)
    if atlas:
        old.strokes(a, districts, CREAM, .95, 2.45, .64)
    old.strokes(a, districts, '#334155' if atlas else SLATE, .48, 2.5, .78 if atlas else .80)
    old.strokes(a, border, '#1A2633' if atlas else PRIMARY, .95, 2.8)
    old.strokes(a, rail, '#111827' if atlas else '#B8C2CC', .58 if atlas else .32, 3.2, .85)
    if atlas:
        a.add_patch(Circle((0, 0), 12, fill=False, ec=CREAM, lw=1.25, alpha=.80, zorder=3.9))
    a.add_patch(Circle((0, 0), 12, fill=False, ec='#1A2633' if atlas else SLATE,
                       lw=.72 if atlas else .50, alpha=1 if atlas else .65,
                       ls=(0, (3, 2.4)), zorder=4))
    return a


def map_label(a, name, xy, position, atlas=False, hub=False):
    a.annotate(name, xy, xytext=position, textcoords='axes fraction', ha='center', va='center',
               fontsize=6.6, linespacing=1.65, color=PRIMARY, zorder=12,
               bbox=dict(boxstyle='round,pad=.16', fc=WHITE, ec='#94A3B8' if atlas else '#CBD5E1', lw=.38),
               arrowprops=dict(arrowstyle='-', color=PRIMARY, lw=.52, shrinkA=1, shrinkB=1))
    if not hub:
        a.scatter(*xy, s=7, color=PRIMARY, edgecolor=WHITE, lw=.42, zorder=10)


def china_hex_map(f, rect, city):
    limit = 36 if city == 'beijing' else 34
    frame = (-limit, -limit, limit, limit)
    a = china_basemap(f, rect, city, frame, atlas=True)
    patches, colors = old.hexmap(city)
    a.add_collection(PatchCollection(patches, facecolor=colors, edgecolor=WHITE, lw=.14, zorder=1.5))
    a.scatter(0, 0, s=20, fc=WHITE, ec=PRIMARY, lw=.85, zorder=9)
    a.scatter(0, 0, s=4, fc=PRIMARY, ec='none', zorder=10)
    for name, position in old.ATLAS_LABELS[city].items():
        map_label(a, name, old.stations(city)[name], position, atlas=True)
    old.furniture(a, frame, True)


def china_map_key(f, y):
    for x, label, style, color in [
        (4, 'City centre', 'centre', PRIMARY), (27, '12 km ring', '--', PRIMARY),
        (50, 'Rail track', '-', '#111827'), (70, 'District border', '-', '#334155'),
        (98, 'Water', 'fill', WATER), (114, 'Unsampled', 'fill', CREAM), (138, 'Outside', 'fill', STONE)
    ]:
        a = box(f, x, y-1.4, 4.5, 2.8)
        a.set(xlim=(0, 1), ylim=(0, 1))
        a.set_axis_off()
        if style == 'centre':
            a.scatter(.5, .5, s=19, fc=WHITE, ec=PRIMARY, lw=.8)
            a.scatter(.5, .5, s=4, fc=PRIMARY, ec='none')
        elif style == 'fill':
            a.add_patch(Rectangle((.02,.08), .96,.84, fc=color, ec=SHORE if color==WATER else SLATE, lw=.4))
        else:
            a.plot([0,1], [.5,.5], style, color=color, lw=.48 if label=='District border' else .72)
        txt(f, x+5.3, y, label, 6.4)


def china_flow_map(f, rect, rays, panel):
    city = rays.city.iat[0]
    frame = old.mapframe(panel, 'A')
    a = china_basemap(f, rect, city, frame, atlas=False)
    d = rays.sort_values('ray_rank', ascending=False)
    origins = d[['origin_x_km', 'origin_y_km']].to_numpy()
    ends = d[['park_x_km', 'park_y_km']].to_numpy()
    endpoints = np.vstack((origins, ends))
    assert (endpoints.min(axis=0) >= frame[:2]).all() and (endpoints.max(axis=0) <= frame[2:]).all()
    delta = ends-origins
    controls = (origins+ends)/2 + .045*np.column_stack((-delta[:,1], delta[:,0]))
    weights = np.log1p(d.flow_per_day.abs().to_numpy())
    weights = ((weights-weights.min())/np.ptp(weights))**.66
    color = R if panel.endswith('1') else T
    for origin, control, end, weight in zip(origins, controls, ends, weights):
        path = MplPath([origin, control, end], [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3])
        a.add_patch(PathPatch(path, fill=False, ec=color, lw=.22+.63*weight,
                              alpha=.13+.32*weight, capstyle='round', zorder=5))
    hubs = d.drop_duplicates('park_id')
    if panel == 'a1':
        hubs = hubs[hubs.park_total_per_day > 0]
    elif panel == 'a2':
        hubs = hubs[hubs.park_total_per_day < 0]
    scale = np.sqrt(hubs.park_total_per_day.abs()/hubs.park_total_per_day.abs().max())
    a.scatter(hubs.park_x_km, hubs.park_y_km, s=2.2+16*scale, fc=color, ec=WHITE, lw=.52, zorder=7)
    if panel in old.HUBS:
        for (pid, source, name), pos in zip(old.HUBS[panel], old.LABEL_POS[panel]):
            match = hubs[hubs.park_source_name == source]
            assert len(match)==1 and str(match.park_id.iat[0]).removesuffix('.0')==pid
            row = match.iloc[0]
            map_label(a, name, (row.park_x_km, row.park_y_km), pos, hub=True)
    else:
        for name, pos in old.LABEL_POS[panel].items():
            map_label(a, name, old.stations(city)[name], pos)
    old.furniture(a, frame, False)


def fig1():
    f=sheet(172)
    for i,city in enumerate(old.CITIES):
        x=3+i*78
        head(f,x,5,'ab'[i],city.title())
        txt(f,x+6,10,['1.5 km hexagons  ·  28 rail lines','1.2 km hexagons  ·  20 rail lines'][i],6.8,M)
        china_hex_map(f,(x,14,75,75),city)
    china_map_key(f,94)
    old.keybar(f,47,101,65)
    rule(f,113)
    head(f,4,119,'c','Outer-rail reversals and citywide exposure inequality')
    txt(f,12,127,'Reversals among eligible origins (%)',7.2,I,True)
    txt(f,87,127,'Population-weighted Gini',7.2,I,True)
    d=pd.read_csv(old.HEX_FILE)
    a=box(f,13,133,60,23)
    for i,(city,c) in enumerate(zip(old.CITIES,[T,R])):
        z=d.query("record_type=='radial_band' and city==@city").set_index('radial_band_km').loc[old.RADIAL]
        a.plot(range(4),100*z.b5_reversal_share,marker=['o','s'][i],ms=3.5,lw=1.25,color=c)
    a.set(xticks=range(4),xticklabels=[b+' km' for b in old.RADIAL],yticks=[0,20,40,60],ylim=(-2,62))
    grid(a)
    gini(f,(90,133,61,23))
    totals=d[d.record_type=='corridor_total'].set_index('city')
    for i,(city,c) in enumerate(zip(old.CITIES,[T,R])):
        txt(f,10+i*76,166,f'{city.title()}   {100*totals.loc[city,"b5_reversal_share"]:.1f}% outer-rail reversal',7,c,True)
    return f


def pulse():
    return frozen['jan26_pulse_pp']


def fig2():
    f=sheet(222)
    d=pd.read_csv(old.OD_FILE,dtype={'park_id':str})
    for i,city in enumerate(old.CITIES):
        for j in range(2):
            ix=2*i+j
            x=3.5+78*j
            y=5+84*i
            panel='ab'[i]+str(j+1)
            rays=d.query("record_type=='ray' and panel==@panel")
            assert len(rays)==800
            head(f,x,y,'abcd'[ix],['Beijing · pocket parks','Beijing · ecological parks','Shanghai · pocket parks','Shanghai · large parks'][ix])
            sub=(f'{rays.class_net_per_day.iat[0]:+,.0f} visits/day · make-up minus rest' if i==0
                 else ['Workday commuters · noon and evening','Rest-day leisure · afternoon'][j])
            txt(f,x+1,y+5.8,sub,6.7,[R,T][j])
            china_flow_map(f,(x+.9,y+9,71.2,71.2),rays,panel)
    rule(f,172)
    txt(f,5,178,'Trip distance across all signed origin–destination pairs',8.2,I,True)
    for j,panel in enumerate(['a1','a2','b1','b2']):
        x=5+76*(j%2)
        y=183+8*(j//2)
        txt(f,x,y+1.6,['BJ pocket','BJ ecological','SH pocket','SH large'][j],6.5)
        z=d.query("record_type=='strip' and scope=='all_signed_dyads' and panel==@panel")
        old.strip(f,x+19,y,51,z,'C')
    old.legend(f,200)
    rule(f,205)
    txt(f,5,211,'26 January · evening commuter share',8.2,I,True)
    e={r['regime']:r['commuter_share']*100 for r in frozen['evening']}
    txt(f,5,217,f'Matched Sundays  {e["matched_rest"]:.1f}%     →     Make-up Sunday  {e["adjusted_workday"]:.1f}%',7,M)
    txt(f,151,214,f'{pulse():+.2f} pp',11,T,True,'right')
    return f


@lru_cache(None)
def boundaries():
    b=ROOT/'data/boundaries'
    states=gpd.read_file(b/'cb_2020_us_state_20m.zip')
    states=states[~states.STUSPS.isin(['AK','HI','PR','GU','VI','MP','AS'])].to_crs(5070)
    world=gpd.read_file(b/'ne_110m_admin_0_countries.zip')
    return states, world[world.ADM0_A3.ne('ATA')].to_crs(8857)


def transform(epsg,lon,lat):
    return Transformer.from_crs(4326,epsg,always_xy=True).transform(lon,lat)


def world_map(f,rect,labels=False):
    a=box(f,*rect)
    _,world=boundaries()
    iso={'USA':'US','CAN':'CA','GBR':'GB','DEU':'DE','JPN':'JP','AUS':'AU'}
    est={k:val('global/'+v+'/parks_pct','r3d') for k,v in iso.items()}
    cols=[SEA(.22+.78*est[k]/max(est.values())) if k in est else O if k=='CHN' else '#E6E9E7' for k in world.ADM0_A3]
    world.plot(ax=a,color=[mpl.colors.to_hex(c) for c in cols],edgecolor='white',linewidth=.26)
    a.set(xlim=(-17.5e6,17.5e6),ylim=(-7.2e6,8.6e6),aspect='equal')
    a.set_axis_off()
    if labels:
        lonlat={'USA':(-100,38),'CAN':(-103,60),'GBR':(-2,54),'DEU':(10,51),'JPN':(138,37),'AUS':(134,-25),'CHN':(110,32)}
        positions={'USA':(.07,.45),'CAN':(.17,.88),'GBR':(.37,.99),'DEU':(.61,.99),'JPN':(.93,.80),'AUS':(.91,.13),'CHN':(.65,.36)}
        for k,pos in positions.items():
            label=('China · city estimates' if k=='CHN' else f'{iso[k]}  {est[k]:+.1f}')
            a.annotate(label,transform(8857,*lonlat[k]),xytext=pos,textcoords='axes fraction',ha='center',va='center',
                fontsize=6.6,color=I,bbox=dict(fc='white',ec='none',pad=1.2),arrowprops=dict(arrowstyle='-',color=M,lw=.55,shrinkA=0))
    return a


@lru_cache(None)
def county_data():
    return pd.read_csv(PLOT/'us_county_spatial_holiday_lift.csv',dtype={'CBSA':str,'county_fips':str})


def us_map(f,rect,hero=False):
    a=box(f,*rect)
    d=county_data()
    if hero:
        d=d[d.is_metro]
    states,_=boundaries()
    states.plot(ax=a,color=WARM,edgecolor=G,linewidth=.37)
    x,y=transform(5070,d.lon,d.lat)
    a.scatter(x,y,c=d.hol_lift,cmap=DIV,norm=Normalize(-25,25,clip=True),
              s=(2+np.sqrt(d.E_TOTPOP/1e5)*(3.6 if hero else 1.65)),lw=.17,edgecolors=WHITE,alpha=.93)
    a.set(xlim=(-2.55e6,2.43e6),ylim=(.17e6,3.25e6),aspect='equal')
    a.set_axis_off()
    if hero:
        cities=[('New York',-74,40.71,.91,.62),('Boston',-71.06,42.36,.96,.86),('Chicago',-87.63,41.88,.59,.89),
                ('Detroit',-83.05,42.33,.77,.88),('Atlanta',-84.39,33.75,.86,.36),('Dallas',-96.8,32.78,.43,.18),
                ('Denver',-104.99,39.74,.29,.66),('Los Angeles',-118.24,34.05,.12,.27)]
        for label,lon,lat,tx,ty in cities:
            a.annotate(label,transform(5070,lon,lat),xytext=(tx,ty),textcoords='axes fraction',fontsize=6.6,ha='center',va='center',
                       bbox=dict(fc='white',ec='none',pad=1.1),arrowprops=dict(arrowstyle='-',lw=.55,color=I))
    return a


def ramp(f,x,y,w,cmap,labels):
    a=box(f,x,y,w,2.3)
    for i in range(120):
        a.add_patch(Rectangle((i/120,0),1.02/120,1,fc=cmap(i/119),ec='none'))
    a.set_axis_off()
    for i,t in enumerate(labels):
        txt(f,x+w*i/(len(labels)-1),y+5.3,t,6.3,M,ha='center')


def gradient(f,rect):
    a=box(f,*rect)
    d=read('us_county_gradient')
    for i,(label,col) in enumerate([('core_county',B),('suburban_county',T)]):
        z=d[d.county_role==label].set_index('inc_tertile').loc[['Low','Mid','High']]
        a.plot(range(3),z['mean'],color=col,marker=['s','o'][i],ms=3.8,lw=1.35)
    a.set(xticks=range(3),xticklabels=['Low','Mid','High'],yticks=[0,5,10,15],ylim=(-4,17),xlim=(-.15,2.15))
    grid(a)
    a.axhline(0,color=G,lw=.55)


def national_key(f,x,y):
    countries=['AU','CA','DE','GB','JP','US']
    for row in range(2):
        txt(f,x,y+4.7*row,'     '.join(f'{cc} {val("global/"+cc+"/parks_pct","r3d"):+.1f}' for cc in countries[3*row:3*row+3]),6.0,T,True)


def china_note():
    bj=100*np.expm1(val('beijing/full/ratio','rest_3_5d'))
    sh=100*np.expm1(val('shanghai/ratio','r3d'))
    return f'Beijing {bj:+.1f}%  ·  Shanghai {sh:+.1f}%'


@lru_cache(None)
def atlas_layer(filename):
    return gpd.read_file(ROOT/'data/boundaries'/(filename+'.zip'))


def atlas_world(f, rect):
    a = map_axes(f, rect, (-17.45e6, -7.15e6, 17.45e6, 8.55e6), OCEAN)
    for lat in range(-60, 90, 30):
        lon = np.linspace(-180, 180, 241)
        a.plot(*transform(8857, lon, np.full_like(lon, lat)), color='#B4CDE0', ls='--', lw=.30, zorder=.5)
    for lon in range(-180, 181, 60):
        lat = np.linspace(-89, 89, 179)
        a.plot(*transform(8857, np.full_like(lat, lon), lat), color='#B4CDE0', ls='--', lw=.30, zorder=.5)
    world = atlas_layer('ne_50m_admin_0_countries')
    world = world.loc[world.ADM0_A3.ne('ATA')].to_crs(8857)
    iso = {'AUS':'AU', 'CAN':'CA', 'DEU':'DE', 'GBR':'GB', 'JPN':'JP', 'USA':'US'}
    values = {code: val('global/'+key+'/parks_pct', 'r3d') for code, key in iso.items()}
    study = world.ADM0_A3.isin([*iso, 'CHN'])
    # Simplify shared edges together so adjacent generalized borders still match.
    shapes = world.geometry.simplify_coverage(9000)
    shapes[~study].plot(ax=a, color=STONE, edgecolor='#88929E', lw=.35, zorder=1)
    colors = [O if code=='CHN' else mpl.colors.to_hex(SEA(.22+.78*values[code]/max(values.values())))
              for code in world.loc[study, 'ADM0_A3']]
    shapes[study].plot(ax=a, color=colors, edgecolor=PRIMARY, lw=.62, zorder=2)
    lakes = atlas_layer('ne_50m_lakes').to_crs(8857)
    major = lakes.geometry[lakes.geometry.area > 10e9].simplify(6000)
    major.plot(ax=a, color=WATER, edgecolor=SHORE, lw=.30, zorder=2.2)


@lru_cache(None)
def chicago_data():
    d = read('us_megacity_tracts_spatial')
    assert set(d.CBSA)=={16980}
    fips = set(d.county_fips.astype(str))
    assert len(fips)==14
    d = d.dropna(subset=['EP_NOVEH', 'warm_rate'])
    assert len(d)==2044 and d.tract19.is_unique
    cx, cy = transform(26916, d.cbd_lon.iat[0], d.cbd_lat.iat[0])
    x, y = transform(26916, d.lon, d.lat)
    x, y = (x-cx)/1000, (y-cy)/1000
    # Preserve the B3 bin lattice; pad the viewport separately to fill the twin frames.
    extent = (np.floor(x.min()/5)*5-2, np.ceil(x.max()/5)*5+2,
              np.floor(y.min()/5)*5-2, np.ceil(y.max()/5)*5+2)
    mid = (extent[0]+extent[1])/2
    width = (extent[3]-extent[2])*73/72
    frame = (mid-width/2, extent[2], mid+width/2, extent[3])
    return d, fips, cx, cy, x, y, extent, frame


def atlas_conus(f, rect):
    frame = (-2.55e6, .12e6, 2.43e6, 3.28e6)
    a = map_axes(f, rect, frame, OCEAN)
    world = atlas_layer('ne_50m_admin_0_countries')
    # Include the Caribbean land visible at the southeast corner of the frame.
    neighbors = world[world.ADM0_A3.isin(['CAN','MEX','CUB','BHS'])].to_crs(5070)
    neighbors.geometry.simplify(1400).plot(ax=a, color=STONE, edgecolor='#88929E', lw=.40, zorder=1)
    states = atlas_layer('cb_2020_us_state_500k')
    states = states[~states.STUSPS.isin(['AK','HI','PR','GU','VI','MP','AS'])].to_crs(5070)
    land = states.geometry.simplify_coverage(1500)
    land.plot(ax=a, color=US_LAND, edgecolor='#5B6773', lw=.45, zorder=2)
    lakes = atlas_layer('ne_50m_lakes')
    lakes = lakes[lakes.name.isin(['Lake Superior','Lake Michigan','Lake Huron','Lake Erie','Lake Ontario'])]
    lakes = lakes.to_crs(5070).geometry.simplify(900)
    lakes.plot(ax=a, color=WATER, edgecolor=SHORE, lw=.50, zorder=2.4)
    d = county_data()
    x, y = transform(5070, d.lon, d.lat)
    assert len(d)==813 and d.county_fips.is_unique
    assert np.all((x>frame[0]) & (x<frame[2]) & (y>frame[1]) & (y<frame[3]))
    a.scatter(x, y, c=d.hol_lift, cmap=DIV, norm=Normalize(-25,25,clip=True),
              s=2+np.sqrt(d.E_TOTPOP/1e5)*1.65, ec='#2B3540', lw=.22, zorder=3)
    # Keep the continental perimeter above the thematic marks while retaining
    # the distinct blue shore along the Great Lakes.
    perimeter = land.union_all().boundary.difference(lakes.union_all().buffer(1500))
    old.strokes(a, perimeter, PRIMARY, .88, 3.1)
    _, _, cx, cy, _, _, _, (west,south,east,north) = chicago_data()
    window = sh.box(cx+1000*west, cy+1000*south, cx+1000*east, cy+1000*north)
    project = Transformer.from_crs(26916, 5070, always_xy=True)
    locator = sh.transform(window.segmentize(20000), project.transform, interleaved=False)
    old.strokes(a, locator.boundary, WHITE, 1.55, 4)
    old.strokes(a, locator.boundary, PRIMARY, .75, 4.1)
    a.annotate('c', locator.bounds[2:], xytext=(8,9), textcoords='offset points', ha='center',
               fontsize=6.5, fontweight='bold', color=PRIMARY, zorder=5,
               bbox=dict(boxstyle='round,pad=.11', fc=WHITE, ec=SLATE, lw=.38),
               arrowprops=dict(arrowstyle='-', color=PRIMARY, lw=.5))


def atlas(v):
    f=sheet({'B1':162,'B2':168,'B3':182}[v])
    count=len(county_data())
    if v=='B1':
        head(f,4,5,'a','Three-day breaks across six national mobility panels')
        world_map(f,(5,11,149,65),True)
        txt(f,6,79,'Green · park mobility change (pp)',7,T,True)
        txt(f,6,85,'Ochre · city welfare ratios (%)',7,O,True)
        txt(f,72,85,china_note(),7)
        rule(f,91)
        head(f,4,97,'b','Federal holiday park lift')
        head(f,103,97,'c','Income gradient')
        us_map(f,(2,102,96,48))
        txt(f,7,153,f'{count} counties · lift (pp)',6.6)
        ramp(f,58,150,31,DIV,['≤−25','0','≥25'])
        gradient(f,(111,109,40,32))
        grad=read('us_county_gradient').set_index(['county_role','inc_tertile'])['mean']
        for i,(role,label,col) in enumerate([('core_county','Core',B),('suburban_county','Suburban',T)]):
            txt(f,102,149+i*5,f'{label}    '+ '   '.join(f'{grad.loc[role,q]:+.2f}' for q in ['Low','Mid','High']),6.0,col,True)
        txt(f,102,159,'US counties · equal month weights (pp)',6.2,M)
    elif v=='B2':
        head(f,4,5,'a','Federal holiday park lift in metropolitan counties')
        us_map(f,(4,9,151,88),True)
        txt(f,7,99,'Same-county, same-month change (pp)',7,M)
        ramp(f,94,96,51,DIV,['≤−25','0','≥25'])
        rule(f,106)
        head(f,4,112,'b','Three-day park lift (pp)')
        head(f,85,112,'c','US county income gradient')
        world_map(f,(3,116,76,29))
        national_key(f,6,149)
        txt(f,5,161,'Welfare · '+china_note(),6.1,O,True)
        gradient(f,(97,118,52,21))
        txt(f,92,148,'Core',6.5,B,True)
        txt(f,108,148,'Suburban',6.5,T,True)
        txt(f,131,148,'Lift (pp)',6.4,M)
        txt(f,92,154,'Weekly warm-season low-income gap',6.4)
        txt(f,89,160,f'March 2020 split: {val("weekly/archive_pre/season","warm_x_low"):+.3f} / {val("weekly/archive_post/season","warm_x_low"):+.3f} pp',6.5,I,True)
    else:
        head(f,4,5,'a','Three-day park lift (pp)')
        head(f,81,5,'b','Federal holiday park lift')
        atlas_world(f,(4,10,73,41))
        atlas_conus(f,(82,9,73,44))
        national_key(f,5,53)
        txt(f,5,64,'Welfare · '+china_note(),6.1,O,True)
        txt(f,83,57,f'{count} counties · lift (pp)',6.4)
        ramp(f,120,55.5,32,DIV,['≤−25','0','≥25'])
        rule(f,70)
        head(f,4,76,'c','Chicago–Naperville–Elgin · tract-level access')
        for x, color, label in [(103, US_LAND, 'MSA counties'), (130, STONE, 'Other counties')]:
            key = box(f, x, 74.7, 4, 2.6)
            key.set_axis_off()
            key.add_patch(Rectangle((.02,.06), .96,.88, fc=color, ec=SLATE, lw=.42))
            txt(f, x+5, 76, label, 6.2, M)
        chicago_pair(f)
    return f


def chicago_pair(f):
    d, fips, cx, cy, xx, yy, extent, frame = chicago_data()
    view = sh.box(*frame)

    def local(geometry):
        projected = geometry.to_crs(26916)
        return projected.affine_transform([.001, 0, 0, .001, -cx/1000, -cy/1000]).intersection(view.buffer(2))

    states = atlas_layer('cb_2020_us_state_500k').set_index('STUSPS')
    states = local(states.loc[['IL','IN','WI','MI']].geometry)
    counties = atlas_layer('cb_2020_us_county_20m').set_index('GEOID')
    counties = local(counties[counties.STATEFP.isin(['17','18','55','26'])].geometry)
    counties = counties[~counties.is_empty]
    assert fips <= set(counties.index)
    msa = counties.loc[sorted(fips)].union_all().intersection(states.union_all())
    inside = counties.index.isin(fips)
    # Only shared administrative edges are borders. The shoreline gets its own ink.
    def shared_edges(areas):
        left, right = areas.sindex.query(areas, predicate='intersects')
        pairs = left < right
        return sh.union_all(sh.intersection(areas.array[left[pairs]], areas.array[right[pairs]]))

    lakes = atlas_layer('ne_10m_lakes')
    michigan = local(lakes.loc[lakes.name.eq('Lake Michigan'), 'geometry']).iloc[0]
    # Within the 10m shore's generalization band, follow the shoreline-clipped
    # 500k Census land, including harbours. Distances here are projected km.
    water = michigan.buffer(1.5).difference(states.union_all()).simplify(.045)
    county_edges = shared_edges(counties).difference(water)
    state_edges = shared_edges(states).difference(water)
    perimeter = counties[inside].union_all().boundary.intersection(counties[~inside].union_all().boundary)
    sampled_land = msa.difference(water).intersection(view)
    loop_x, loop_y = transform(26916, -87.6278, 41.8820)  # State & Madison in the Loop
    loop = ((loop_x-cx)/1000, (loop_y-cy)/1000)
    lake_label = (27, 44)
    assert water.covers(sh.Point(*lake_label))
    state_labels = {'WI':(-107,72), 'IL':(-116,15), 'IN':(72,-113)}
    assert all(states.loc[tag].covers(sh.Point(*xy)) for tag, xy in state_labels.items())
    for i,(col,title,cmap) in enumerate([('EP_NOVEH','Households without a vehicle',CLAY),('warm_rate','Warm-season park visitation',SEA)]):
        x0=4+i*78
        txt(f,x0+1,84,title,7.4,I,True)
        a = map_axes(f, (x0,89,73,72), frame, STONE)
        old.polygon_layer(a, msa, US_LAND, .5)
        v=d[col]*(100 if i else 1)
        vmin,vmax=[(0,45),(15,30)][i]
        cells = a.hexbin(xx, yy, C=v, gridsize=43, extent=extent, reduce_C_function=np.mean,
                         cmap=cmap, vmin=vmin, vmax=vmax, linewidths=.13, edgecolors=WHITE, zorder=1.5)
        cells.set_clip_path(patch_from_polygon(sampled_land, transform=a.transData))
        old.polygon_layer(a, water, WATER, 2.4)
        old.strokes(a, water.boundary, SHORE, .75, 2.6)
        old.strokes(a, county_edges, SLATE, .42, 2.7, .78)
        old.strokes(a, perimeter.difference(water), PRIMARY, .90, 2.8)
        old.strokes(a, state_edges, PRIMARY, .92, 3)
        for radius in [15,30]:
            a.add_patch(Circle(loop, radius, fill=False, ls=(0,(3,2.3)), lw=.68, ec=PRIMARY, zorder=3.5))
        a.plot(*loop, '+', color=WHITE, ms=6, mew=2.2, zorder=4)
        a.plot(*loop, '+', color=PRIMARY, ms=6, mew=1.0, zorder=4.1)
        a.text(*lake_label, 'Lake Michigan', ha='center', va='center', fontsize=6.7,
               fontstyle='italic', color='#345C78', zorder=5)
        for tag, xy in state_labels.items():
            a.text(*xy, tag, ha='center', va='center', color='#52606D', fontsize=6.3, zorder=5,
                   bbox=dict(boxstyle='round,pad=.09', fc=STONE, ec='none', alpha=.88))
        old.furniture(a, frame, False)
        ramp(f,x0+12,164,50,cmap,[('≤15%' if i else '0%'),f'{(vmin+vmax)/2:g}%',f'≥{vmax}%'])
    txt(f,5,174.5,f'{len(d):,} tracts with both measures · hexagons show tract means · rings at 15 and 30 km from the Loop',6.6,M)
    txt(f,5,179,'Visitation is the share visiting parks in an ordinary May–October week, 2017–2019.',6.6,M)


def duration(a,model,terms,x,color,marker,percent=False,ls='-'):
    v=np.array([[coef(model,t)[k] for k in ['beta','ci_low','ci_high']] if t else [0,0,0] for t in terms])
    if percent:
        v=100*np.expm1(v)
    legendline(a,x,*v.T,color,marker,ls)


def fig4():
    f=sheet(118)
    head(f,4,6,'a','Six-country daily mobility')
    head(f,82,6,'b','Chinese park welfare ratios')
    txt(f,10,13,'271 regions · two-day weekend reference',6.8,M)
    txt(f,88,13,'Ecological relative to pocket parks (%)',6.8,M)
    a=box(f,13,24,61,62)
    b=box(f,93,24,59,62)
    for y,c,m in [('parks_pct',T,'o'),('work_pct',R,'s')]:
        duration(a,'global/pooled/'+y,['r1d',None,'r3d','r4d','r5d'],range(1,6),c,m)
    for s,c,m,ls in [('full',T,'o','-'),('urban',B,'s',':')]:
        duration(b,'beijing/'+s+'/ratio',['rest_1d',None,'rest_3_5d','rest_8d'],[1,2,4,8],c,m,True,ls)
    duration(b,'shanghai/ratio',['r1d',None,'r3d','r7d'],[1,2,3,7],R,'D',True)
    for ax in [a,b]:
        grid(ax)
        ax.axhline(0,color=M,lw=.6,ls='--')
        ax.set_xlabel('Consecutive rest days')
    a.set(xticks=range(1,6),xticklabels=['1','2','3','4','5+'],ylabel='Mobility change (pp)')
    b.set(xticks=[1,2,3,4,7,8],xticklabels=['1','2','3','3–5','7','8'],ylabel='Welfare ratio change (%)')
    txt(f,10,102,'Parks',7.3,T,True)
    txt(f,32,102,'Workplaces',7.3,R,True)
    txt(f,85,100,'Beijing · full',6.8,T,True)
    txt(f,118,100,'Beijing · built-up',6.8,B,True)
    txt(f,85,106,'Shanghai',6.8,R,True)
    txt(f,6,113,'Shading gives 95% intervals. Beijing pools three- and five-day breaks. Two days is the reference.',6.8,M)
    return f


def forest(f,rect,rows,domain,ticks,precision=2):
    """Point estimates, marginal 95% intervals and a separate number column."""
    x,y,w,h=rect
    a=box(f,x,y,w,h)
    a.axvline(0,color=G,lw=.65)
    n=len(rows)
    for i,(label,model,term) in enumerate(rows):
        s=coef(model,term)
        c=T if s['beta']>=0 else R
        a.fill_betweenx([i-.13,i+.13],s['ci_low'],s['ci_high'],color=c,alpha=.18,lw=0)
        a.plot([s['ci_low'],s['ci_high']],[i,i],color=c,lw=.82)
        a.plot(s['beta'],i,'o',color=c,ms=3.2)
        txt(f,x+w+2,y+h*(i+.5)/n,f'{s["beta"]:+.{precision}f}',6.4,c,True)
    a.set(ylim=(n-.5,-.5),xlim=domain,xticks=ticks,yticks=range(n),yticklabels=[r[0] for r in rows])
    a.tick_params(axis='y',length=0,pad=3,labelsize=6.5)
    a.spines['left'].set_visible(False)
    grid(a,'x')
    return a


US=[('Warm holiday','county/season','hol_warm'),('Warm × suburban','county/season','hol_warm_x_sub'),
    ('Warm × low','county/season','hol_warm_x_low'),('All holidays × low','county/all','hol_x_low'),
    ('Work-adjusted × low','county/adjusted','hol_x_low'),('3 d work × sub. × low','county/rest_work','r3d_x_sub_low'),
    ('Thu vs Tue','county/placebo','is_thu')]
CN=[('Beijing 3–5 d × low','beijing/full/ratio','rest_3_5d_x_low'),('Shanghai 3 d × low','shanghai/ratio','r3d_x_low'),
    ('Work × outer','beijing/matched/cbd','work_x_outer'),('Work × outer × low','beijing/matched/cbd','work_x_outer_low'),
    ('Beijing 6 d work','beijing/work/urban','work_6d')]


def fig5():
    f=sheet(134)
    head(f,4,5,'a','Holiday access and work schedules')
    txt(f,6,13,'589 US counties · mobility (pp)',7.4,I,True)
    txt(f,82,13,'Chinese park welfare (log points)',7.4,I,True)
    forest(f,(31,19,32,42),US,(-22,38),[-20,0,20])
    forest(f,(111,19,30,42),CN,(-.4,.24),[-.3,0,.2],3)
    txt(f,5,69,'US models weight county-days by population. China’s matched weekend contrasts use CBD welfare.',6.5,M)
    rule(f,75)
    head(f,4,81,'b','Beijing · holiday consumer-surplus crossover')
    a=box(f,19,91,66,30)
    d=read('beijing_crossover')
    for i,(tag,z) in enumerate(d.groupby('park_type',sort=False)):
        c=[R,T][i]
        a.plot(range(3),z.cs_km_eq/1000,marker=['s','o'][i],ms=4,lw=1.6,color=c)
        row=z.iloc[-1]
        txt(f,95,94+i*17,['Core pocket parks','Suburban ecological parks'][i],7.5,c,True)
        txt(f,95,100+i*17,f'{int(row.n_parks)} parks · {row.housing_cny_m2:,.0f} CNY/m²',6.8,M)
        txt(f,95,105+i*17,' → '.join(f'{v/1000:.0f}' for v in z.cs_km_eq)+f'k  ({row.pct_vs_workday:+.1f}%)',7,c)
    a.set(xticks=range(3),xticklabels=['Workday','Rest day','Holiday'],ylabel='1,000 km-equivalents',yticks=[300,400,500])
    grid(a)
    return f


def fig6():
    f=sheet(126)
    head(f,4,5,'a','Shanghai · value of travel time')
    head(f,81,5,'b','Calendar and access policies')
    txt(f,8,13,'Outer-area welfare, high / low income',6.8,M)
    z=read('valuation_grid')
    p=z[z.city=='shanghai'].pivot(index='k_vot',columns='eta',values='outer_high_to_low')
    a=box(f,15,21,56,48)
    surface=a.contourf(p.columns,p.index,p.to_numpy(),levels=np.linspace(.63,1.17,160),norm=TwoSlopeNorm(vmin=.63,vcenter=1,vmax=1.17),cmap=LinearSegmentedColormap.from_list('phase',[T,WARM,R]),extend='both',antialiased=False)
    surface.set_edgecolor('face')
    surface.set_linewidth(.14)
    parity=read('shanghai_parity')
    a.plot(parity.eta,parity.k_vot,color=I,lw=1.25)
    a.text(.09,.55,'Pro-poor',color=WHITE,weight='bold',fontsize=7.8)
    a.text(.696,.92,'Pro-rich',color=I,weight='bold',fontsize=6,ha='center')
    a.annotate('1.00×',(.62,.66),(.42,.8),fontsize=6.8,arrowprops=dict(arrowstyle='-',color=I,lw=.6))
    a.set(xlim=(0,.75),ylim=(0,1),xticks=[0,.25,.5,.75],yticks=[0,.5,1],xlabel='Income elasticity (η)',ylabel='Wage fraction (k)')
    txt(f,6,86,'Equal-time → monetary valuation',7.4,I,True)
    for i,(city,c) in enumerate([('shanghai',T),('beijing',B)]):
        s=z[z.city==city].set_index(['eta','k_vot']).outer_high_to_low
        txt(f,7,94+7*i,city.title(),7,c,True)
        txt(f,35,94+7*i,f'{s.loc[0,0]:.3f}  →  {s.loc[.7,1.]:.3f}',7.5,I,True)
    txt(f,7,112,'Monetary endpoint: η = 0.70, k = 1.',6.6,M)
    txt(f,84,13,'1   Remove compressed rest schedules (%)',6.8,I,True)
    one=[('1 d rest','beijing/full/ratio','rest_1d'),('6 d work','beijing/work/urban','work_6d'),('Work × outer × low','beijing/matched/cbd','work_x_outer_low')]
    two=[('Six OECD (pp)','global/pooled/parks_pct','r3d',None),('Beijing (%)','beijing/full/ratio','rest_3_5d','rest_3_5d_x_low'),
         ('Shanghai (%)','shanghai/ratio','r3d','r3d_x_low'),('US warm (pp)','county/season','hol_warm','hol_warm_x_low'),('US all (pp)','county/all','hol_wkday','hol_x_low')]
    def bars(rect,labels,values,gaps,lim):
        ax=box(f,*rect)
        ax.axvline(0,color=G,lw=.65)
        for i,(v,g) in enumerate(zip(values,gaps)):
            ax.barh(i,v,height=.49,color=T)
            ax.text(v+1.2,i,f'{v:+.1f}',va='center',fontsize=6,color=T,weight='bold')
            if g is not None:
                ax.barh(i,g,height=.49,color=R)
                ax.text(g-1.2,i,f'{g:+.1f}',ha='right',va='center',fontsize=6,color=R)
        ax.set(yticks=range(len(labels)),yticklabels=labels,ylim=(len(labels)-.5,-.5),xlim=lim,xticks=[])
        ax.tick_params(axis='y',length=0,labelsize=6.4)
        for sp in ['left','bottom']:ax.spines[sp].set_visible(False)
    bars((110,18,43,23),[r[0] for r in one],[100*np.expm1(-val(m,t)) for _,m,t in one],[None]*3,(0,40))
    txt(f,84,48,'2   Longer breaks and the low-income gap',6.8,I,True)
    v=[]; gaps=[]
    for _,m,t,gt in two:
        tf=(lambda b:100*np.expm1(b)) if m.startswith(('beijing','shanghai')) else float
        v.append(tf(val(m,t)))
        gaps.append(tf(val(m,gt)) if gt else None)
    bars((104,54,50,41),[r[0] for r in two],v,gaps,(-27,59))
    txt(f,87,99,'Main gain',6.4,T,True)
    txt(f,111,99,'Low-income gap',6.4,R,True)
    txt(f,84,107,'3   Transit and shift-work equalization',6.8,I,True)
    txt(f,84,114,'Full offset of the income gap is assumed.',6.5,M)
    txt(f,84,120,'Main gains refer to the reference groups.',6.5,M)
    return f


def ed1():
    f=sheet(138)
    head(f,4,5,'a','382 US metropolitan areas · weekly park visitation')
    txt(f,7,13,'Normal weeks · warm × low income',7.2,I,True)
    txt(f,84,13,'Holiday weeks · adjusted contrasts',7.2,I,True)
    rows=[(label,'weekly/'+tag+'/season','warm_x_low') for label,tag in [('All years','all'),('2017–19','pre'),('2020–22','post'),('Before Mar 2020','archive_pre'),('Mar 2020 onward','archive_post')]]
    forest(f,(29,20,35,38),rows,(-.7,.1),[-.6,-.3,0],3)
    rows=[('Thanksgiving · all','weekly/all/holiday_season_adjusted','h4d'),('2017–19','weekly/pre/holiday_season_adjusted','h4d'),('2020–22','weekly/post/holiday_season_adjusted','h4d'),
          ('3 d federal · all','weekly/all/duration','h3d'),('Midmonth placebo¹','weekly/pre/placebo','fake_hol')]
    forest(f,(111,20,28,38),rows,(-2.6,.75),[-2,-1,0],3)
    txt(f,6,65,'Seasonal contrasts use stratum and year-month FE. Low-income gaps refer to core and inner strata.',6.5,M)
    txt(f,6,70,f'Holiday and placebo models absorb stratum × month and year-month. Three-day p = {coef("weekly/all/duration","h3d")["p"]:.2f}.  ¹2017–19.',6.5,M)
    additive=master['metadata']['additive_fe_weekly_reference']
    fake=next(r['beta'] for r in additive if r['term']=='fake_hol')
    txt(f,6,75,f'Before March 2020: strict Thanksgiving {val("weekly/archive_pre/holiday_season_adjusted","h4d"):+.3f} pp; additive-FE midmonth placebo {fake:+.3f} pp.',6.5,M)
    rule(f,79)
    head(f,4,85,'b','589 US counties · income, car access and work schedules')
    rows=[('Household log income (per SD)','county/continuous','hol_x_zinc'),('Zero-vehicle share (per SD)','county/continuous','hol_x_znoveh'),
          ('Holiday workplace mobility','county/work','hol_wkday'),('3 d work × suburban × low','county/rest_work','r3d_x_sub_low')]
    forest(f,(52,93,78,29),rows,(-38,12),[-30,-20,-10,0,10])
    txt(f,7,133,'Points give estimates in pp. Intervals use date and metro clustering with the conservative variance floor.',6.7,M)
    return f


def ed2():
    f=sheet(146)
    head(f,4,5,'a','Exposure inequality across residential baselines')
    for i,(city,col) in enumerate(zip(old.CITIES,[T,R])):
        txt(f,10+47*i,13,city.title(),7,col,True)
        a=box(f,10+47*i,18,38,28)
        s=old.read('curves.csv').query("record_type=='lorenz' and city==@city").pivot(index='cumulative_population_share',columns='baseline',values='cumulative_green_exposure_share')
        a.plot([0,1],[0,1],lw=.6,color=G)
        for k,c,ls in [('B1',G,':'),('B3',T,'-'),('B5',R,'--')]:
            a.plot(s.index,s[k],ls=ls,color=c,lw=1.1)
        a.set(xticks=[0,.5,1],yticks=[0,.5,1],xlim=(0,1),ylim=(0,1))
    txt(f,105,13,'Weighted Gini · B1–B6',7,I,True)
    gini(f,(109,18,42,28))
    txt(f,7,55,'Lorenz curves: cumulative population (x), exposure (y)',6.4,M)
    for i,(s,c) in enumerate([('B1 local',G),('B3 all-day',T),('B5 rest',R)]):
        txt(f,86+i*23,55,s,6.4,c,True)
    rule(f,60)
    head(f,4,66,'b','Beijing · six observed weekends and 200 conditional permutations')
    a=box(f,15,77,79,22)
    d=old.read('beijing_models.csv').query("panel=='balanced' and ecology=='is_pure_eco_park'")
    days=sorted(k for k in d.design.unique() if k.startswith('event_'))
    null=old.read('placebos.csv')
    for i,(term,c) in enumerate([('work_E_core',R),('rest_E_eco',T)]):
        s=d[d.term==term].set_index('design').loc[['pooled',*days]]
        x=np.arange(7)+(i-.5)*.24
        v,lo,hi=[100*np.expm1(s[k]) for k in ['beta','lo_unit_date','hi_unit_date']]
        a.errorbar(x,v,[v-lo,hi-v],fmt=['s','o'][i],color=c,lw=.7,capsize=1,ms=2.7)
        a.scatter(7.2+(i-.5)*.42+np.random.default_rng(42+i).uniform(-.08,.08,len(null)),100*np.expm1(null[term]),s=1.4,lw=0,color=c,alpha=.4)
    a.axhline(0,color=G,lw=.6)
    a.set(xticks=range(8),xticklabels=['Pool',*[pd.Timestamp(day[6:]).strftime('%d/%m') for day in days],'Null'],ylabel='Change per IQR (%)')
    txt(f,101,77,'Core pocket · work',6.8,R,True)
    txt(f,101,83,'Ecological · rest',6.8,T,True)
    txt(f,101,90,f'Permutation p = {frozen["table_S8"][0]["Two-sided p"]:.3f}',6.8)
    txt(f,101,97,f'Rest − work: {frozen["table_S9"][0]["Rest minus work"]:+.3f} km',6.8)
    rule(f,108)
    head(f,4,114,'c','Shanghai · commuter share over the day')
    a=box(f,17,120,78,17)
    d=old.read('subdaily.csv')
    for i,(reg,c) in enumerate([('adjusted_workday',R),('matched_rest',T)]):
        s=d[d.regime==reg].set_index('segment').loc[['morning','noon','afternoon','evening']]
        a.plot(range(4),100*s.commuter_share,marker=['s','o'][i],ms=3,lw=1.15,color=c)
    a.set(xticks=range(4),xticklabels=['Morning','Noon','Afternoon','Evening'],ylabel='Share (%)')
    grid(a)
    txt(f,103,121,'26 January · make-up Sunday',6.5,R,True)
    txt(f,103,127,'Matched rest Sundays',6.5,T,True)
    txt(f,103,136,f'{pulse():+.2f} pp in the evening',7.4,I,True)
    return f


def main():
    funcs=[fig1,fig2,lambda:atlas('B1'),lambda:atlas('B2'),lambda:atlas('B3'),fig4,fig5,fig6,ed1,ed2]
    for idx,(name,func) in enumerate(zip(NAMES,funcs),1):
        if sys.argv[1:] and str(idx) not in sys.argv[1:]:
            continue
        print('Rendering',name,flush=True)
        f=func()
        path=FIG/name
        path.parent.mkdir(parents=True,exist_ok=True)
        f.savefig(path.with_suffix('.pdf'),metadata={'CreationDate':None,'ModDate':None,'Creator':'Urban mobility research'})
        f.savefig(path.with_suffix('.png'),dpi=300)
        plt.close(f)
        if name == 'fig3_map_candidates/Fig3_map_variant_B3':
            for suffix in ['.pdf', '.png']:
                shutil.copyfile(path.with_suffix(suffix), FIG/(CANONICAL_ATLAS+suffix))


if __name__=='__main__':
    main()
