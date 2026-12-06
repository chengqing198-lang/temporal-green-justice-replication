"""Refit the published models with the versioned mobility deposits."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from paths import D,PROC,RAW,ROOT

def beijing_inputs():
    cal=pd.read_csv(D/'beijing_matched_days.csv')
    bits=cal.groupby('date').event_bit.agg(lambda x: int(np.bitwise_or.reduce(x)))
    bits.index=pd.to_datetime(bits.index)
    path=PROC/'beijing_makeup_weekend_dyadic_panel.parquet'
    tmp=path.with_suffix('.part')
    units=pd.Index(pd.read_csv(D/'beijing_origins.csv',dtype={'unit_id':str}).unit_id)
    parks=pd.Index(pd.read_csv(D/'beijing_parks.csv').park_id)
    membership=np.zeros((len(units),len(parks)),dtype=np.uint8)
    source=pq.ParquetFile(RAW/'daily_unit_park_visits.parquet')
    cols=['unit_id','park_id','date','daily_visit_flow']
    schema=pa.schema([source.schema_arrow.field(k) for k in cols])
    with pq.ParquetWriter(tmp,schema) as writer:
        for batch in source.iter_batches(columns=cols,batch_size=131072):
            frame=batch.to_pandas()
            flags=pd.to_datetime(frame.date).map(bits)
            mask=flags.notna()
            if not mask.any():continue
            frame=frame[mask]
            i=units.get_indexer(frame.unit_id);j=parks.get_indexer(frame.park_id)
            assert min(i.min(),j.min())>=0
            np.bitwise_or.at(membership,(i,j),flags[mask].to_numpy(np.uint8))
            writer.write_table(pa.Table.from_pandas(frame,schema=schema,preserve_index=False))
    tmp.replace(path)
    i,j=np.nonzero(membership)
    pd.DataFrame(dict(unit_id=units[i],park_id=parks[j],event_membership_bits=membership[i,j])).to_parquet(PROC/'beijing_event_active_pairs.parquet',index=False)

def shanghai_inputs():
    from graph_archive import Reader,entries,graphs,SIZE,MD5
    archive=Path(os.environ.get('GREENMOVE_ZIP',ROOT/'local_raw'/'GreenMove.zip'))
    if archive.stat().st_size!=SIZE:raise ValueError('Unexpected GreenMove v1 size')
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream,'md5').hexdigest()!=MD5:raise ValueError('Unexpected GreenMove v1 checksum')
    schema=pa.schema([(k,pa.string()) for k in ['date','segment','poly_id','park_id']]+[(k,pa.float64()) for k in ['flow','commuter_ratio']])
    path=PROC/'shanghai_greenmove_edges.parquet'
    tmp=path.with_suffix('.part')
    with archive.open('rb') as stream,pq.ParquetWriter(tmp,schema) as writer:
        reader=Reader(iter(lambda:stream.read(1<<20),b''))
        n=0
        for row,raw,_ in entries(reader):
            if row['status']!='complete' or not row['path'].endswith('.pkl') or 'segment' not in row['path']:continue
            g,_=graphs(raw);date=re.search(r'2014-\d{2}-\d{2}',row['path'])[0]
            seg=Path(row['path']).stem
            values=[]
            for u,p,e in g.edges(data=True):
                if g.nodes[u]['type']=='park':u,p=p,u
                values.append((date,seg,u,p,e['flow'],e['commuter_ratio']))
            frame=pd.DataFrame.from_records(values,columns=schema.names)
            writer.write_table(pa.Table.from_pandas(frame,schema=schema,preserve_index=False))
            n+=len(frame)
        if n!=8570430:raise ValueError('Unexpected edge count')
    tmp.replace(path)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',choices=['beijing','shanghai','regular','permutations'])
    args=parser.parse_args()
    if args.model=='beijing':
        from beijing import Beijing
        beijing_inputs()
        model=Beijing()
        for panel in ['balanced','positive']:
            model.run(model.cal,panel,'pooled')
            for e in model.events:model.run(model.cal[model.cal.event_date==e],panel,'event_'+e)
        model.placebo()
    elif args.model=='shanghai':
        import shanghai
        shanghai_inputs();shanghai.run()
    elif args.model=='regular':
        import regular
        regular.run()
    else:
        import permutations
        permutations.run()
