"""Recalculate distributional and schedule contrasts from aggregate inputs."""
from pathlib import Path
import math
import pandas as pd
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'derived_data'
def load(name):return pd.read_csv(DATA/(name+'.csv'),float_precision='round_trip')
def distribution(values,weights):
    levels,group=np.unique(values,return_inverse=True)
    mass=np.bincount(group,weights=weights)
    end=mass.cumsum()/mass.sum()
    exposure=(mass*levels).cumsum()
    exposure=np.r_[0,exposure/exposure[-1]]
    gini=1-np.sum(np.diff(np.r_[0,end])*(exposure[1:]+exposure[:-1]))
    rank=(end-mass/(2*mass.sum()))[group]
    median=levels[np.searchsorted(end,.5)]
    return gini,rank,median

def reproduce():
    results=[]
    for city in ('beijing','shanghai'):
        units=load(city+'_residential_measures')
        ledger=load('inequality').query("city==@city and spatial_group=='citywide' and comparison=='defined_baseline'")
        ledger=ledger[ledger.cohort==('active' if city=='beijing' else 'all')]
        ranks={}
        for k in ['B1','B2','B3','B4','B5','B5_net','B6']:
            gini,rnk,median=distribution(units[k].to_numpy(),units.population.to_numpy())
            ranks[k]=rnk,median
            expected=ledger[ledger.baseline==k].gini.item()
            assert abs(gini-expected)<1e-11,(city,k,gini,expected)
            results.append((city,k+' Gini',gini))
        eligible=(units.corridor=='outer_rail')&(units.B3>=ranks['B3'][1])
        for k in ('B5','B6'):
            flip=(ranks['B3'][0]-ranks[k][0]>=.2)|(units[k]<ranks[k][1])
            count=(eligible&flip).sum()
            results.append((city,'B3 to '+k+' reversal share',count/eligible.sum()))
            l=load('table_S4')
            r=l[(l.City==city.title())&(l.Target==k)].iloc[0]
            assert count==r.Reversals and eligible.sum()==r.Eligible
    bj=load('beijing_models')
    fake=load('placebos')
    for term in ['work_E_core','rest_E_eco']:
        r=bj[(bj.model_id=='pooled_balanced_is_pure_eco_park_None')&(bj.term==term)].iloc[0]
        p=(1+(abs(fake[term])>=abs(r.beta)).sum())/(len(fake)+1)
        sand=math.erfc(abs(r.beta/r.se_unit_date)/math.sqrt(2))
        assert abs(sand-r.p_unit_date)<1e-12
        results.extend([('beijing',term+' percent',100*math.expm1(r.beta)),('beijing',term+' permutation p',p),('beijing',term+' two-way p',sand)])
    totals=load('beijing_destination_totals').groupby('park_class')[['work_visits_per_day','rest_visits_per_day']].sum()
    for k,r in totals.iterrows():results.append(('beijing',k+' work minus rest visits/day',r.iloc[0]-r.iloc[1]))
    sh=load('subdaily').query("segment=='evening'").set_index('regime')
    treated=sh.loc['adjusted_workday']
    control=sh.loc['matched_rest']
    change=100*(treated.commuter/treated.flow-control.commuter/control.flow)
    assert abs(change-sh.loc['event_minus_matched_rest','commuter_share_jump_pp'])<1e-10
    results.append(('shanghai','Evening commuter share change (pp)',change))
    dest=ROOT/'reproduced';dest.mkdir(exist_ok=True)
    out=pd.DataFrame(results,columns=['city','comparison','value'])
    out.to_csv(dest/'comparisons.csv',index=False)
    print(out.to_string(index=False))
if __name__=='__main__':reproduce()
