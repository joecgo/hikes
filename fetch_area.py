"""Main roads and water for the map at the top of a section on the list of hikes, from Overture Maps (OpenStreetMap data).
usage: python3 fetch_area.py W S E N area.json     (needs pyarrow and shapely; takes a minute or two)"""
import json,sys,os
from concurrent.futures import ThreadPoolExecutor
import pyarrow as pa, pyarrow.parquet as pq, pyarrow.fs as fs, pyarrow.compute as pc, shapely
W,S,E,N=map(float,sys.argv[1:5]); rel='2026-12-16.0'
s3=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=os.environ.get('HTTPS_PROXY'),tls_ca_file_path=os.environ.get('SSL_CERT_FILE') or None)
def one(path,cols,flt):
    f=pq.ParquetFile(s3.open_input_file(path)); rows=[]; md=f.metadata
    names=[md.row_group(0).column(i).path_in_schema for i in range(md.row_group(0).num_columns)]
    ix={k:names.index('bbox.'+k) for k in('xmin','xmax','ymin','ymax')}
    for g in range(md.num_row_groups):
        m=md.row_group(g); st=lambda k:m.column(ix[k]).statistics
        if st('xmin').min>E or st('xmax').max<W or st('ymin').min>N or st('ymax').max<S: continue
        t=f.read_row_group(g,columns=cols+['geometry','bbox']); b=t['bbox']
        q=lambda k:pc.struct_field(b,k)
        t=t.filter(pc.and_(pc.and_(pc.less(q('xmin'),E),pc.greater(q('xmax'),W)),pc.and_(pc.less(q('ymin'),N),pc.greater(q('ymax'),S))))
        t=t.filter(pc.is_in(t[flt[0]],value_set=pa.array(flt[1]))) if flt else t
        for r in t.to_pylist():
            r.pop('bbox'); geo=shapely.from_wkb(r.pop('geometry')); r['name']=(r.pop('names') or {}).get('primary')
            if geo.geom_type.endswith('Polygon'):
                geo=geo.intersection(shapely.box(W-.02,S-.02,E+.02,N+.02))
                if geo.is_empty or geo.area*8e9<60000: continue
                geo=geo.simplify(.0001)
            r['geom']=shapely.geometry.mapping(geo); rows.append(r)
    return rows
def q(theme,typ,cols,flt=None):
    fl=[x.path for x in s3.get_file_info(fs.FileSelector(f'overturemaps-us-west-2/release/{rel}/theme={theme}/type={typ}')) if x.is_file]
    with ThreadPoolExecutor(24) as ex: return sum(ex.map(lambda p:one(p,cols,flt),fl),[])
with ThreadPoolExecutor(2) as ex:
    a=ex.submit(q,'transportation','segment',['id','names','class','routes'],('class',['motorway','trunk','primary','secondary']))
    b=ex.submit(q,'base','water',['id','names','class','subtype'])
    r=dict(road=a.result(),water=b.result())
json.dump(r,open(sys.argv[5],'w'),default=str)
print({k: len(v) for k, v in r.items()})
