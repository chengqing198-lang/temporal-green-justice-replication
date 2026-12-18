from base import *
# Dates in each list follow the archived mobility flags in chronological order.
school={
 'US':('New York City, core summer','200701-200831 210701-210831 220701-220831'),
 'CA':('Ontario, core summer','200701-200831 210701-210831 220701-220831'),
 'GB':('London, core summer','200801-200831 210801-210831 220801-220831'),
 'DE':('Berlin, summer','200625-200807 210624-210806 220707-220819'),
 'JP':('Yokohama, scheduled summer','200803-200816 210721-210826 220721-220826'),
 'AU':('NSW Eastern Division','200413-200424 200706-200717 200928-201009 201221-210126 210405-210416 210628-210709 210920-211001 211220-220127 220411-220422 220704-220715 220926-221007'),
 'Beijing':('Beijing, compulsory education','250707-250831 260124-260301'),
 'Shanghai':('Shanghai, winter','140117-140210')}
ny="New Year’s Day";gf='Good Friday';em='Easter Monday';xm='Christmas Day';bx='Boxing Day'
us=["Washington’s Birthday","Memorial Day","Independence Day","Labor Day","Columbus Day","Veterans Day","Thanksgiving Day","Day after Thanksgiving",xm]
ca=[gf,"Victoria Day","Canada Day","Civic Holiday","Labour Day","Thanksgiving Day","Remembrance Day",xm,bx]
uk=[gf,em,"Early May bank holiday","Spring bank holiday","Summer bank holiday",xm,bx]
de=['Karfreitag','Ostermontag','Tag der Arbeit','Christi Himmelfahrt','Pfingstmontag','Tag der Deutschen Einheit','1. Weihnachtstag','2. Weihnachtstag']
au=[gf,em,'Anzac Day','Queen’s Birthday',xm,bx]
jp='元日 成人の日 建国記念の日 天皇誕生日 春分の日 昭和の日 憲法記念日 みどりの日 こどもの日 海の日 山の日 敬老の日 秋分の日 スポーツの日 文化の日 勤労感謝の日'.split()
sub='振替休日'
names=dict(US=us+[ny,'Birthday of Martin Luther King, Jr.']+us[:2]+['Juneteenth National Independence Day']+us[2:]+[ny,'Birthday of Martin Luther King, Jr.']+us[:2]+['Juneteenth National Independence Day']+us[2:5],
 CA=ca+[ny]+ca+[ny]+ca[:6],GB=uk+[ny]+uk+[ny]+uk[:4]+['Platinum Jubilee bank holiday',uk[4],'Bank holiday for the State Funeral of Queen Elizabeth II'],
 DE=de+['Neujahr']+de+['Neujahr']+de[:6],AU=au+[ny,'Australia Day']+au+[ny,'Australia Day']+au[:4]+['National Day of Mourning for Her Majesty The Queen'],
 JP=[jp[3],sub]+jp[4:9]+[sub,jp[9],jp[13],jp[10],jp[11],jp[12]]+jp[14:]+jp[:10]+[jp[13],jp[10],sub,jp[11],jp[12]]+jp[14:]+jp[:14])
def stamp(x):return pd.to_datetime(x,format='%y%m%d')
def calendar(cc,g=None):
 if g is not None:
  t=g.drop_duplicates('date').set_index('date').sort_index()[['is_holiday','is_rest','run_len']].copy()
  assert len(t)==974 and g.groupby('date').is_holiday.nunique().max()==1
  t['original_holiday_name']=''
  t.loc[t.is_holiday,'original_holiday_name']=names[cc]
  t['is_makeup_workday']=False
  t['is_statutory_holiday']=t.is_holiday
  if cc=='US':t.loc[t.original_holiday_name.eq('Day after Thanksgiving'),'is_statutory_holiday']=False
  if cc=='CA':
   t.loc[t.original_holiday_name.eq('Civic Holiday'),'is_statutory_holiday']=False
   for dt in ['210930','220930','220919']:
    t.loc[stamp(dt),['original_holiday_name','is_statutory_holiday']]=['National Day for Truth and Reconciliation' if dt!='220919' else 'National Day of Mourning',dt!='220919']
  # retain actual weekend dates as well as substitute/observed dates
  pairs={'US':'200703:200704 210618:210619 210705:210704 211224:211225 211231:220101 220620:220619','CA':'201228:201226 211227:211225 211228:211226 220103:220101','AU':'201228:201226 210426:210425 211227:211225 211228:211226 220103:220101','GB':'201228:201226 211227:211225 211228:211226 220103:220101'}
  t['observance']=''
  for pair in pairs.get(cc,'').split():
   observed,actual=map(stamp,pair.split(':'))
   t.loc[actual,['original_holiday_name','is_statutory_holiday']]=[t.loc[observed,'original_holiday_name'],True]
   t.loc[observed,'observance']='observed/substitute'
  if cc=='CA':t.loc[stamp('220919'),'observance']='federal public service only'
  if cc=='AU':t.loc[stamp('210426'),'observance']='regional substitute'
  t.loc[t.is_holiday&~t.is_statutory_holiday,'observance']='customary or regional closure'
  observed=t.index
 else:
  be=cc=='Beijing'
  t=pd.read_csv(calbj if be else calsh,parse_dates=['date']).set_index('date').sort_index()[['holiday_name','calendar_day_type']]
  observed=pd.to_datetime(pd.read_csv(bj if be else sh).date.unique())
  t['is_holiday']=t.holiday_name.notna()
  t['is_makeup_workday']=t.calendar_day_type.eq('adjusted_workday')
  t['is_rest']=t.is_holiday|t.calendar_day_type.eq('rest_day')
  t['original_holiday_name']=t.holiday_name.fillna('')
  t['observance']=t.calendar_day_type
  if be:
   t.loc[stamp('260215'),['original_holiday_name','observance']]=['春节','announced rest block']
   stat='250501 250502 250531 251001 251002 251003 251006 260101 260216 260217 260218 260219 260405 260501 260502'
  else:stat='140101 140131 140201 140202 140405'
  t['is_statutory_holiday']=t.index.isin(list(map(stamp,stat.split())))
  t=t.drop(columns=['holiday_name','calendar_day_type'])
 t['country_or_city']=cc
 t['iso_weekday']=t.index.dayofweek+1
 t['is_regular_weekend']=(t.iso_weekday>=6)&~(t.is_holiday|t.is_makeup_workday|t.is_statutory_holiday|t.original_holiday_name.ne(''))
 school_ref,dates=school[cc]
 t['school_reference']=school_ref
 t['is_school_holiday_window']=False
 for period in dates.split():
  x,y=map(stamp,period.split('-'));t.loc[x:y,'is_school_holiday_window']=True
 t['date']=t.index
 t['rest_run_len']=0
 t['block_len_days']=0
 t['holiday_block_start']=pd.NaT;t['holiday_block_end']=pd.NaT
 t['block_name']=''
 for _,r in t.groupby(t.is_rest.ne(t.is_rest.shift()).cumsum()):
  if not r.is_rest.iloc[0]:continue
  t.loc[r.index,'rest_run_len']=len(r)
  if r.is_holiday.any():
   t.loc[r.index,'holiday_block_start']=r.index.min()
   t.loc[r.index,'holiday_block_end']=r.index.max()
   t.loc[r.index,'block_len_days']=len(r)
   t.loc[r.index,'block_name']=' / '.join(r.original_holiday_name[r.original_holiday_name.ne('')].unique())
 t['panel_observed']=t.index.isin(observed)
 if g is not None:
  # The last observed Saturday belongs to a full ordinary weekend.
  t['rest_run_len']=t.run_len.where(t.is_rest,0).astype(int)
 # Preserve the source-based coding for replication alongside institutional exceptions.
 for k in ['rest_run_len','block_len_days','holiday_block_start','holiday_block_end','block_name']:
  t['panel_'+k]=t[k]
 if cc=='CA':
  for dt,length in [('210930',1),('220930',3),('220919',3)]:
   when=stamp(dt)
   start=when-2*pd.Timedelta(days=1) if dt=='220919' else when
   end=start+(length-1)*pd.Timedelta(days=1)
   t.loc[start:end,'holiday_block_start']=start
   t.loc[start:end,'holiday_block_end']=end
   t.loc[start:end,'block_len_days']=length
   t.loc[start:end,'block_name']=t.at[when,'original_holiday_name']
   t.loc[start:end,'rest_run_len']=length
 t['institutional_rest']=t.rest_run_len.gt(0)
 t['is_holiday_name_only']=t.original_holiday_name.ne('')&~t.is_holiday
 t['holiday_group']=np.where((cc=='JP')&(t.index.strftime('%m%d')>='0429')&(t.index.strftime('%m%d')<='0506')&t.is_holiday,'Golden Week','')
 return t.drop(columns='run_len',errors='ignore').reset_index(drop=True)
if __name__=='__main__':
 d0=pd.read_parquet(globf)
 t=pd.concat([calendar(cc,g) for cc,g in d0.groupby('country_region_code')]+[calendar('Beijing'),calendar('Shanghai')],ignore_index=True)
 t=t[['country_or_city','date','iso_weekday']+[k for k in t if k not in ['country_or_city','date','iso_weekday']]]
 raw=t.copy()
 for k in ['rest_run_len','block_len_days','holiday_block_start','holiday_block_end','block_name']:
  raw[k]=raw['panel_'+k]
 raw.to_parquet(tmp/'cal.parquet')
 t=t[t.panel_observed]
 assert len(t)==6334 and not t.duplicated(['country_or_city','date']).any()
 print(t.groupby('country_or_city')[['is_holiday','is_school_holiday_window']].sum())
 save(t,'1_seven_country_daily_institutional_calendar')

