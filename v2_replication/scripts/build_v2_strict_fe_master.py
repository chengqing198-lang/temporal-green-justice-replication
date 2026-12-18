"""Rebuild the harmonized master from read-only panels. Run using the project Python with -B."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'
PLOT = OUT / 'plot_data'
P25 = ROOT / 'inputs' / '25_paper3d_welfare_duration_justice'
PROC = P25 / 'data/processed'
AUDITED = P25 / 'outputs/reference/plot_data'
P24 = ROOT / 'inputs' / '24_welfare_duration_income_funnel'
FROZEN = ROOT / 'inputs' / '23_paper3c_temporal_green_justice/archive/github_replication'
DER = FROZEN / 'derived_data'
MODELS = {}
META = {}
LEVEL = norm.ppf(.975)


def panel(name):
    return pd.read_parquet(PROC / (name + '.parquet'))


def crossing(d, cols):
    return d.groupby(cols, sort=False, observed=True).ngroup()


def fit(name, d, y, terms, fe, clusters, weight=None):
    """Weighted alternating projections and score sandwich; retain only identified contrasts."""
    cols = list(dict.fromkeys([y, *terms, *fe, *clusters] + ([weight] if weight else [])))
    s = d[cols].dropna()
    if weight:
        s = s.loc[s[weight] > 0]
    w = s[weight].to_numpy(float) if weight else np.ones(len(s))
    m = s[[y, *terms]].to_numpy(float, copy=True)
    groups = [pd.factorize(s[c])[0] for c in fe]
    totals = [np.bincount(g, weights=w) for g in groups]
    for iteration in range(500):
        change = 0.
        for g, total in zip(groups, totals):
            for v in m.T:
                shift = np.bincount(g, weights=w*v) / total
                change = max(change, abs(shift).max())
                v -= shift[g]
        if change < 1e-9:
            break
    else:
        raise ValueError(f'FE projections did not converge in {name}')
    yy = m[:, 0]
    keep = abs(m[:, 1:]).max(axis=0) > 1e-9
    x = m[:, 1:][:, keep]
    wx = x * np.sqrt(w[:, None])
    beta, _, rank, _ = np.linalg.lstsq(wx, yy*np.sqrt(w), rcond=None)
    if rank != x.shape[1]:
        raise ValueError('Collinear regressors in ' + name)
    bread = np.linalg.inv(wx.T @ wx)
    resid = yy - x @ beta
    scores = x * (w*resid)[:, None]
    def variances(codes):
        n = codes.max()+1
        by = np.column_stack([np.bincount(codes, weights=v) for v in scores.T])
        return np.square(by @ bread).sum(axis=0)*n/(n-1)
    v = variances(pd.factorize(s[clusters[0]])[0])
    if len(clusters) == 2:
        other = variances(pd.factorize(s[clusters[1]])[0])
        both = variances(crossing(s, clusters).to_numpy())
        v = np.maximum.reduce([v+other-both, v, other])
    if not np.all(np.isfinite(v) & (v > 0)):
        raise ValueError('Invalid estimated variance in ' + name)
    coefs = {}
    for t,b,se in zip(np.array(terms)[keep], beta, np.sqrt(v)):
        coefs[t] = dict(beta=b,se=se,p=2*norm.sf(abs(b/se)),ci_low=b-LEVEL*se,ci_high=b+LEVEL*se)
    MODELS[name] = dict(outcome=y, n=len(s), fe=fe, clusters={c:s[c].nunique() for c in clusters},
                        fe_groups={c:s[c].nunique() for c in fe}, weight=weight, absorbed_or_absent=np.array(terms)[~keep].tolist(),
                        iterations=iteration+1, coefficients=coefs)
    return coefs


def daily(name, unit):
    d = panel(name)
    d = d[d.date.between('2020-06-01','2022-10-31')].copy()
    d['date_str'] = d.date.dt.strftime('%Y-%m-%d')
    d[unit+'_ym'] = crossing(d,[unit,'year_month'])
    return d


def global_daily():
    d = daily('global_6country_daily_mobility_2020_2022','region_id')
    md = d.date.dt.month*100+d.date.dt.day
    d = d[md.between(104,1222)]
    META['global_source_regions'] = panel('global_6country_daily_mobility_2020_2022').region_id.nunique()
    META['global_regions'] = d.region_id.nunique()
    rest = d[d.is_rest].copy()
    terms = ['r1d','r3d','r4d','r5d']
    for k,t in zip([1,3,4,5],terms):
        rest[t] = rest.run_len.clip(upper=5).eq(k)
    for cc,g in [('pooled',rest),*rest.groupby('country_region_code')]:
        for y in ['parks_pct','work_pct']:
            fit(f'global/{cc}/{y}',g,y,terms,['region_id_ym'],['date_str'])
    g = d[(~d.is_rest) & d.dow.isin([1,3])].copy()
    g['is_thu'] = g.dow.eq(3)
    fit('global/placebo',g,'parks_pct',['is_thu'],['region_id_ym'],['date_str'])


def counties():
    d = daily('us_county_daily_mobility_2020_2022','county_fips')
    weekdays = d[d.dow < 5].copy()
    normal = weekdays[~weekdays.is_holiday].groupby('county_fips_ym').parks_pct.mean()
    h = weekdays[weekdays.is_holiday].copy()
    h['lift'] = h.parks_pct - h.county_fips_ym.map(normal)
    lift = h.groupby('county_fips').lift.agg(hol_lift='mean',n_holidays='count').dropna()
    monthly = h.groupby(['county_fips','year_month']).lift.mean().groupby('county_fips').agg(hol_lift_equal_month='mean',n_months='count')
    lift = lift.join(monthly)
    info = panel('us_counties_master')
    info = info.merge(d[['county_fips','inc_tertile']].drop_duplicates(),validate='1:1').merge(lift,on='county_fips',validate='1:1')
    # The national gradient averages holiday months equally and then counties equally.
    national = info[info.county_role.isin(['core_county','suburban_county'])]
    grad = national.groupby(['county_role','inc_tertile']).hol_lift_equal_month.agg(['mean','count']).reset_index()
    grad.to_csv(PLOT/'us_county_gradient.csv',index=False)
    info = info[~info.USPS.isin(['AK','HI','PR','VI','GU','AS','MP'])].copy()
    info.to_csv(PLOT/'us_county_spatial_holiday_lift.csv',index=False)
    metro = info[info.county_role.isin(['core_county','suburban_county'])]
    
    META['spatial'] = dict(conus=len(info),msa=len(metro),all_states_before_conus_filter=len(lift),metro_including_single_county=int(info.is_metro.sum()),national_core_suburban=len(national),map_estimand='Each county averages holiday-weekday deviations from its same-year-month ordinary weekday mean. Each eligible holiday day has equal weight.',gradient='US core and suburban counties including Alaska and Hawaii. Average holidays within county-month, then average months within county, then average counties within role and income group. Each observed month and each county receives equal weight at its respective aggregation step.')
    d = d[d.county_role.isin(['core_county','suburban_county']) & d.inc_tertile.isin(['High','Mid','Low'])].copy()
    META['county_panel'] = dict(counties=d.county_fips.nunique(),weekdays=int((d.dow<5).sum()))
    d['sub'] = d.county_role.eq('suburban_county')
    d['low'] = d.inc_tertile.eq('Low')
    w = d[d.dow<5].copy()
    w['dow_str'] = w.dow.astype(str)
    w['hol_wkday'] = w.is_holiday
    w['hol_warm'] = w.is_holiday & w.date.dt.month.between(5,10)
    w['hol_cold'] = w.is_holiday & ~w.date.dt.month.between(5,10)
    for t,base in [('hol','hol_wkday'),('hol_warm','hol_warm'),('hol_cold','hol_cold')]:
        for k in ['low','sub']:
            w[t+'_x_'+k] = w[base]*w[k]
    for label,values in [('zinc',np.log(w.med_hh_inc)),('znoveh',w.EP_NOVEH)]:
        w['hol_x_'+label] = w.is_holiday*(values-values.mean())/values.std()
    def reg(label,g,y,xs,dow=True):
        fit('county/'+label,g,y,xs,['county_fips_ym']+(['dow_str'] if dow else []),['date_str','CBSA'],'E_TOTPOP')
    main = ['hol_wkday','hol_x_low','hol_x_sub']
    reg('all',w,'parks_pct',main)
    reg('work',w,'work_pct',main)
    reg('adjusted',w,'parks_pct',main+['work_pct'])
    reg('continuous',w,'parks_pct',['hol_wkday','hol_x_zinc','hol_x_znoveh','hol_x_sub'])
    reg('season',w,'parks_pct',['hol_warm','hol_cold','hol_warm_x_low','hol_cold_x_low','hol_warm_x_sub','hol_cold_x_sub'])
    g = d[d.is_rest].copy()
    for k in [1,3,4]:
        g[f'r{k}d'] = g.run_len.clip(upper=4).eq(k)
    g['r3d_x_sub'] = g.r3d*g['sub']
    g['r3d_x_low'] = g.r3d*g.low
    g['r3d_x_sub_low'] = g.r3d_x_sub*g.low
    reg('rest_work',g,'work_pct',['r1d','r3d','r4d','r3d_x_sub','r3d_x_low','r3d_x_sub_low'],False)
    g = w[(~w.is_holiday)&w.dow.isin([1,3])].copy()
    g['is_thu'] = g.dow.eq(3)
    g['thu_x_low'] = g.is_thu*g.low
    reg('placebo',g,'parks_pct',['is_thu','thu_x_low'],False)


def weekly():
    d = panel('us_498city_weekly_inc_panel')
    d['vr_pct'] = 100*d.wmean_vr
    d['stratum_fe'] = crossing(d,['CBSA','ring','within_ring_inc'])
    d['stratum_fe_month'] = crossing(d,['stratum_fe','month'])
    terms = {'h1d':'holiday_1d_midweek','h3d':'holiday_3d_federal','h4d':'holiday_4d_thanksgiving','hwin':'holiday_winter_xmas_ny'}
    for k,t in terms.items():
        d[k] = d.week_type.eq(t)
    warm = d.month.between(5,10)
    low = d.within_ring_inc.eq('Low')
    d['warm_x_low'] = warm*low
    d['warm_x_outer'] = warm*d.ring.isin(['suburban','exurban'])
    d['warm_x_outer_low'] = d.warm_x_outer*low
    for term in ['h3d','h4d']:
        d[term+'_x_low'] = d[term]*low
        d[term+'_x_outer'] = d[term]*d.ring.isin(['suburban','exurban'])
    d['fake_hol'] = d.week_dt.dt.day.between(15,21)
    d['fake_x_low'] = d.fake_hol*low
    META['weekly'] = dict(raw_metro_matched_tract_weeks=json.loads((P25/'outputs/inventory/inventory.json').read_text('utf-8-sig'))['us_498city_weekly_2017_2022']['metro_matched_rows'],metros=d.CBSA.nunique(),weeks=d.Week.nunique(),tract_weeks=int(d.n_tracts.sum()),start=d.Week.min(),end=d.Week.max(),era_rule='Calendar years; archived-flag sensitivity uses 2020-03-01.')
    d['h3d_warm'] = d.h3d*warm
    d['h3d_cold'] = d.h3d*(~warm)
    d['h3d_warm_x_low'] = d.h3d_warm*low
    d['h3d_cold_x_low'] = d.h3d_cold*low
    d['h3d_warm_x_outer'] = d.h3d_warm*d.ring.isin(['suburban','exurban'])
    d['h3d_warm_x_outer_low'] = d.h3d_warm_x_outer*low
    season_adjusted = ['h3d_warm','h3d_cold','h4d','hwin','h3d_warm_x_low','h3d_warm_x_outer','h3d_warm_x_outer_low','h3d_cold_x_low']
    for era,g in [('all',d),('pre',d[d.year<2020]),('post',d[d.year>=2020]),
                  ('archive_pre',d[d.era=='pre_covid']),('archive_post',d[d.era=='covid_post'])]:
        n = g[g.week_type=='normal_week']
        for name,data,xs,f in [('duration',g,list(terms),'stratum_fe_month'),('holiday_season_adjusted',g,season_adjusted,'stratum_fe_month'),('heterogeneity',g,[*terms,'h3d_x_low','h3d_x_outer','h4d_x_low','h4d_x_outer'],'stratum_fe_month'),('season',n,['warm_x_low','warm_x_outer','warm_x_outer_low'],'stratum_fe'),('placebo',n,['fake_hol','fake_x_low'],'stratum_fe_month')]:
            fit(f'weekly/{era}/{name}',data,'vr_pct',xs,[f,'year_month'],['Week','CBSA'],'pop')


def chicago():
    d = panel('us_tracts_2019_master')
    d = d[d.CBSA.astype(str).eq('16980')].copy()
    weeks = panel('us_498city_weekly_inc_panel')[['Week','week_type','year','month']].drop_duplicates()
    normal = weeks[(weeks.year<2020)&weeks.week_type.eq('normal_week')]
    blocks = []
    for year in [2017,2018,2019]:
        path = P25 / f'data/raw_us_dataverse/Park_Use_Tract_Weekly_Ratios_{year}.tab'
        if not path.exists(): path = P25 / f'data/raw_us_dataverse/Park_Use_Tract_Weekly_Ratios_{year}.tab.gz'
        compression='infer'
        if not path.exists():
            from io import BytesIO
            hashes=json.loads((path.parent/'original_hashes.json').read_text())
            body=b''.join(x.read_bytes() for x in sorted(path.parent.glob(path.name+'.part*')))
            if hashlib.sha256(body).hexdigest()!=hashes[path.name]:
                raise ValueError('Missing or damaged input parts for '+path.name)
            path=BytesIO(body)
            compression='gzip'
        for chunk in pd.read_csv(path,compression=compression,sep='\t',dtype={'Tract_FIPS':str},chunksize=450000):
            chunk['tract19'] = chunk.Tract_FIPS.str.strip("'").str.zfill(11)
            keep = chunk[chunk.tract19.isin(d.tract19)].merge(normal[['Week','month']],on='Week')
            blocks.append(keep[['tract19','Visit_Ratio','month']])
    visits = pd.concat(blocks)
    for tag,g in [('baseline',visits),('warm',visits[visits.month.between(5,10)])]:
        tab = g.groupby('tract19').Visit_Ratio.agg(['mean','count'])
        d = d.join(tab.rename(columns={'mean':tag+'_rate','count':tag+'_n'}),on='tract19')
    d.rename(columns={'ep_noveh':'EP_NOVEH'},inplace=True)
    d.to_csv(PLOT/'us_megacity_tracts_spatial.csv',index=False)
    META['chicago'] = dict(tracts=len(d),baseline_tracts=int(d.baseline_rate.notna().sum()),both=int(d[['warm_rate','EP_NOVEH']].notna().all(axis=1).sum()),rate='Mean Visit_Ratio across observed normal weeks, 2017–2019; warm restricts to May–October.')


def china():
    bj = pd.read_csv(P24/'beijing_400d_welfare_panel.csv')
    bj['stratum_month'] = crossing(bj,['stratum','month'])
    weather = ['temp_c','temp_c2','precip_mm','wind_kmh']
    ys = {'eco':'log_w_eq_eco_common','cbd':'log_w_eq_cbd_common','ratio':'log_ratio_common_gamma'}
    r = bj[bj.block_cat.isin(['rest_1d','rest_2d','rest_3d','rest_5d','rest_8d_nat'])].copy()
    r['rest_1d'] = r.block_cat.eq('rest_1d')
    r['rest_3_5d'] = r.block_cat.isin(['rest_3d','rest_5d'])
    r['rest_8d'] = r.block_cat.eq('rest_8d_nat')
    r['rest_3_5d_x_low'] = r.rest_3_5d*r.inc_low
    r['rest_3_5d_x_outer'] = r.rest_3_5d*r.is_outer
    r['rest_3_5d_x_outer_low'] = r.rest_3_5d_x_outer*r.inc_low
    r['rest_8d_x_low'] = r.rest_8d*r.inc_low
    xs = ['rest_1d','rest_3_5d','rest_8d','rest_3_5d_x_low','rest_3_5d_x_outer','rest_3_5d_x_outer_low','rest_8d_x_low',*weather]
    for sample,g in [('full',r),('urban',r[r.ring.isin(['core','inner','suburban'])])]:
        for tag,y in ys.items():
            fit(f'beijing/{sample}/{tag}',g,y,xs,['stratum_month'],['date'],'pop')
    g = bj[bj.block_cat.isin(['work_3_4d','work_5d','work_6d'])].copy()
    for term in ['work_3_4d','work_6d']:
        g[term] = g.block_cat.eq(term)
    g['work_6d_x_low'] = g.work_6d*g.inc_low
    g['work_6d_x_outer_low'] = g.work_6d_x_low*g.is_outer
    for sample,sub in [('full',g),('urban',g[g.ring.isin(['core','inner','suburban'])])]:
        fit('beijing/work/'+sample,sub,ys['ratio'],['work_3_4d','work_6d','work_6d_x_low','work_6d_x_outer_low',*weather],['stratum_month'],['date'],'pop')
    cal = pd.read_csv(DER/'beijing_matched_days.csv')
    m = bj.merge(cal[['date','event_date','role','within_role_weight']],on='date')
    m['event'] = m.role.eq('event')
    m['m_weight'] = m.within_role_weight*m['pop']
    m['work_x_outer'] = m.event*m.is_outer
    m['work_x_low'] = m.event*m.inc_low
    m['work_x_outer_low'] = m.work_x_outer*m.inc_low
    for tag,y in ys.items():
        fit('beijing/matched/'+tag,m,y,['event','work_x_low','work_x_outer','work_x_outer_low','temp_c','precip_mm'],['stratum','event_date'],['date'],'m_weight')
    sh = pd.read_csv(P24/'shanghai_90d_4seg_welfare_panel.csv')
    day = sh.groupby(['date','month','is_rest','run_len','ring','inc_group','inc_low','pop'],as_index=False)[['weq_cbd_tot','weq_sub_nonc']].sum()
    g = day[day.is_rest.eq(1)].copy()
    g['stratum_month'] = crossing(g,['ring','inc_group','month'])
    g['eco'] = np.log(g.weq_sub_nonc.clip(lower=1e-6))
    g['cbd'] = np.log(g.weq_cbd_tot.clip(lower=1e-6))
    g['ratio'] = g.eco-g.cbd
    for k in [1,3,7]:
        g[f'r{k}d'] = g.run_len.eq(k)
    for k in [3,7]:
        g[f'r{k}d_x_low'] = g[f'r{k}d']*g.inc_low
    for y in ['eco','cbd','ratio']:
        fit('shanghai/'+y,g,y,['r1d','r3d','r7d','r3d_x_low','r7d_x_low'],['stratum_month'],['date'],'pop')


def archived():
    # Verify the distributed geometries, plotted event data, tables and drawing code.
    verified = {}
    for line in (FROZEN/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        digest, relative = line.split(None, 1)
        if relative.startswith('derived_data/') or relative == 'scripts/figures.py':
            actual = hashlib.sha256((FROZEN/relative).read_bytes()).hexdigest()
            if actual != digest:
                raise ValueError('Frozen source differs from manifest: ' + relative)
            verified[relative] = actual
    META['verified_replication_files'] = verified
    audit = json.loads((AUDITED/'PLOT_DATA_AUDIT.json').read_text('utf-8-sig'))
    for stem, dest in [('fig3b_beijing_landcap_vs_cs','beijing_crossover'),('fig4a_vot_phase_grid_bj_sh','valuation_grid')]:
        source = AUDITED/(stem+'.csv')
        body = source.read_bytes()
        assert hashlib.sha256(body).hexdigest() == audit['tables'][stem]['sha256']
        (PLOT/(dest+'.csv')).write_bytes(body)
    grid = pd.read_csv(PLOT/'valuation_grid.csv').set_index(['city','eta','k_vot'])
    delta = max(abs(grid.loc[(p['city'],p['eta'],p['k_vot']),'outer_high_to_low']-p['expected']) for p in audit['vot_comparisons'])
    parity = pd.DataFrame(audit['shanghai_exact_parity_curve'])
    assert np.allclose(grid.outer_high_to_low,grid.high_cny_per_1000/grid.low_cny_per_1000,rtol=1e-12)
    assert len(grid)==672 and delta<.0005 and abs(parity.ratio_check-1).max()<1e-12
    parity.to_csv(PLOT/'shanghai_parity.csv',index=False)
    frozen = {k:pd.read_csv(DER/(k+'.csv'),float_precision='round_trip').to_dict('records')
              for k in ['table_S3','table_S4','table_S6','table_S8','table_S9']}
    evening = pd.read_csv(DER/'subdaily.csv',float_precision='round_trip').query("segment=='evening' and regime in ['adjusted_workday','matched_rest']")
    frozen['jan26_pulse_pp'] = float(pd.read_csv(DER/'subdaily.csv',float_precision='round_trip').query("regime=='event_minus_matched_rest' and segment=='evening'").commuter_share_jump_pp.iloc[0])
    frozen['n_matched_events'] = pd.read_csv(DER/'beijing_matched_days.csv').event_date.nunique()
    frozen['evening'] = json.loads(evening.to_json(orient='records',double_precision=15))
    META['frozen_china'] = frozen
    table = pd.read_csv(AUDITED/'fig2a_us_382metro_warm_cold.csv',float_precision='round_trip')
    META['additive_fe_weekly_reference'] = table[table.term.isin(['h4d','fake_hol'])][['period','term','beta','se','p','source_path']].to_dict('records')
    META['valuation'] = dict(max_abs_diff=delta,grid=grid.reset_index().to_dict('records'),shanghai_parity=parity.to_dict('records'),crossover=pd.read_csv(PLOT/'beijing_crossover.csv').to_dict('records'))


def main():
    PLOT.mkdir(exist_ok=True,parents=True)
    MODELS.clear()
    META.clear()
    for fn in [global_daily,counties,china,weekly,chicago,archived]:
        print(fn.__name__,flush=True)
        fn()
    rows = [dict(model=model,term=t,**v) for model,m in MODELS.items() for t,v in m['coefficients'].items()]
    pd.DataFrame(rows).to_csv(PLOT/'regressions.csv',index=False)
    META['specifications'] = {
        'global':'Rest vs two-day weekends. June 1 2020 through final source date Oct 15 2022, excluding Dec 23–Jan 3. r5d pools 5+ days. Placebo compares ordinary Thursdays with Tuesdays over the same window.',
        'county':'Core and suburban counties with identified income terciles. hol_wkday and hol_warm main effects refer to core non-low counties. Continuous regressors standardized on the eligible weekday panel. r4d pools 4+ days.',
        'weekly':'Population-weighted stratum-week means. Normal weeks reference all four holiday types in the duration model. Seasonal interactions in normal weeks include warm × low, warm × outer and the triple interaction. The low-income coefficient pertains to core/inner strata. The placebo compares normal weeks starting on calendar days 15–21 with other normal weeks.',
        'china':'Population-weighted log outcomes. Beijing weather controls and rest interactions follow the frozen model. Shanghai sums four segments before logging. Rest main effects refer to the omitted income and geography categories. Working weekends use within-role calendar weights times population, event and stratum FE; outcome is log CBD welfare for the cited double exclusion.',
        'identification':'Unit-specific monthly intercepts absorb stable unit-by-month differences. Within-month coincident shocks can remain. The normal-week seasonal model explicitly estimates seasonality using additive stratum and year-month effects.',
        'work_run':'Beijing built-up 6-day main effect and outer × low interaction are recorded separately. The latter attenuates under stratum × month effects.',
        'units':{'mobility':'pp on the Google percent-from-baseline mobility index','weekly':'percentage points of tract residents visiting parks per week','china':'log welfare, or log relative welfare; plotted percentage changes use 100 × expm1(beta)','crossover':'daily CS in km-equivalents; housing prices in CNY per square metre','valuation':'outer high-to-low income welfare ratio'},
        'sources':{'global_county_weekly':str(PROC),'china_daily':str(P24),'frozen_statistics_and_map_geometry':str(DER),'valuation_and_crossover':str(AUDITED),'chicago_week_observations':str(P25/'data/raw_us_dataverse')}}
    META['reference_comparisons'] = {
        'weekly_three_day':{'requested_beta':-.031,'requested_p':.66,'refit':MODELS['weekly/all/duration']['coefficients']['h3d'],'interpretation':'No statistically detectable aggregate three-day effect.'},
        'weekly_thanksgiving_and_placebo':'The season-adjusted strict model reproduces the archived Thanksgiving values for all weeks and the pre-March 2020 era. The simpler duration fit includes an explicit one-day dummy and pools all three-day holidays. The archived +0.134 placebo uses additive FE; the strict placebo estimates are under weekly/*/placebo.',
        'weekly_seasonal_split':'The supplied -0.413/-0.275 gaps reproduce using the source era flag (2020-03-01). The pre/post models instead split on calendar year 2020 as requested.',
        'spatial_gradient':pd.read_csv(PLOT/'us_county_gradient.csv').to_dict('records'),
        'country_duration_support':{k:v['absorbed_or_absent'] for k,v in MODELS.items() if k.startswith('global/') and v['absorbed_or_absent']}}
    master = dict(method='Weighted within-FE least squares. Cluster score sandwiches with G/(G-1); two-way marginal variance is max(V1+V2-V12,V1,V2). Normal 95% intervals. Unidentified terms omitted.',models=MODELS,metadata=META)
    (OUT/'V2_FLAGSHIP_ECONOMETRIC_MASTER.json').write_text(json.dumps(master,indent=2,allow_nan=False,ensure_ascii=False),encoding='utf-8')
    print(f'{len(MODELS)} models, {len(rows)} estimated coefficients',flush=True)


if __name__ == '__main__':
    main()
