"""Compute actual mapped walking-network shortest distances, calibrate WorldPop
population estimates to official 2024 district total, and export SQL & GIS layers.
Requires system Python: GDAL/OGR, numpy, pyproj (all installed in QGIS/GDAL environment).
"""
from pathlib import Path
import sqlite3, math, json, heapq, csv, argparse, collections, hashlib
import numpy as np
from pyproj import Transformer
from osgeo import gdal,ogr,osr
gdal.UseExceptions();ogr.UseExceptions()
HERE=Path(__file__).resolve().parent
WGS=Transformer.from_crs('EPSG:4326','EPSG:32636',always_xy=True)
INV=Transformer.from_crs('EPSG:32636','EPSG:4326',always_xy=True)
OFFICIAL=947330.0
STOP_SNAP=150.0
CELL_SNAP=200.0
GRID_BIN=200.0
LOW=500.0; HIGH=1000.0
RNG=352
def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()
def cs(src):
    return [(x[0],x[1],x[2],x[3]) for x in src]
class Graph:
    def __init__(self,rows,edges):
        self.ids=np.array([r[0] for r in rows],dtype=np.int64)
        self.lon=np.array([r[1] for r in rows]);self.lat=np.array([r[2] for r in rows])
        self.x,self.y=map(np.asarray,WGS.transform(self.lon,self.lat))
        self.idx={int(n):i for i,n in enumerate(self.ids)}
        self.adj=[[] for _ in rows]
        self.edges=[];self.spatial=collections.defaultdict(list)
        # store original way ID and original node IDs, duplicate edges allowed (ways)
        for way,a,b,highway in edges:
            u,v=self.idx[a],self.idx[b];dx=self.x[v]-self.x[u];dy=self.y[v]-self.y[u]
            d=math.hypot(dx,dy)
            if d<.001:continue
            eid=len(self.edges);self.edges.append((u,v,d,way,highway))
            self.adj[u].append((v,d));self.adj[v].append((u,d))
            xs=sorted((self.x[u],self.x[v]));ys=sorted((self.y[u],self.y[v]))
            for i in range(math.floor(xs[0]/GRID_BIN),math.floor(xs[1]/GRID_BIN)+1):
                for j in range(math.floor(ys[0]/GRID_BIN),math.floor(ys[1]/GRID_BIN)+1):
                    self.spatial[i,j].append(eid)
    def snap(self,x,y,maxdist):
        ids=set();ix0=math.floor((x-maxdist)/GRID_BIN);ix1=math.floor((x+maxdist)/GRID_BIN)
        iy0=math.floor((y-maxdist)/GRID_BIN);iy1=math.floor((y+maxdist)/GRID_BIN)
        for i in range(ix0,ix1+1):
            for j in range(iy0,iy1+1):ids.update(self.spatial.get((i,j),()))
        best=(maxdist+1,-1,0.)
        for i in ids:
            u,v,d,_,_=self.edges[i];dx=self.x[v]-self.x[u];dy=self.y[v]-self.y[u]
            t=max(0.,min(1.,((x-self.x[u])*dx+(y-self.y[u])*dy)/(d*d)))
            gap=math.hypot(x-(self.x[u]+t*dx),y-(self.y[u]+t*dy))
            if (gap,i)<best[:2]:best=(gap,i,t*d)
        return None if best[0]>maxdist else (best[1],best[2],best[0])
    def multi_source(self,stops):
        # exact graph distances to snapped stop projections; connector segment included.
        d=np.full(len(self.ids),np.inf);owner=[None]*len(self.ids);heap=[];same_edge=collections.defaultdict(list)
        for stop_id,sp in stops:
            if not sp:continue
            eid,offset,connector=sp;u,v,L,_,_=self.edges[eid]
            same_edge[eid].append((offset,connector,stop_id))
            for node,dd in ((u,offset+connector),(v,L-offset+connector)):
                if dd<d[node] or (dd==d[node] and (owner[node] is None or stop_id<owner[node])):
                    d[node]=dd;owner[node]=stop_id;heapq.heappush(heap,(dd,stop_id,node))
        while heap:
            dist,source,u=heapq.heappop(heap)
            if dist!=d[u] or source!=owner[u]:continue
            for v,length in self.adj[u]:
                nd=dist+length
                if nd<d[v] or (nd==d[v] and (owner[v] is None or source<owner[v])):
                    d[v]=nd;owner[v]=source;heapq.heappush(heap,(nd,source,v))
        return d,owner,same_edge
    def distance(self,sp,routes):
        if not sp:return None,None
        edge,off,connector=sp;u,v,L,_,_=self.edges[edge];d,owner,same=routes
        candidates=[]
        if owner[u]:candidates.append((float(d[u])+off+connector,owner[u]))
        if owner[v]:candidates.append((float(d[v])+L-off+connector,owner[v]))
        for o,c,sid in same.get(edge,()):candidates.append((abs(o-off)+c+connector,sid))
        if not candidates:return None,None
        dist,sid=min(candidates);return sid,dist
def stops_clean(stops,graph):
    # avoid using station centroids where a mapped rail entrance exists nearby.
    ent=np.array([WGS.transform(x[1],x[2]) for x in stops if x[6]=='entrance'])
    unique=set();rows=[];drop=0
    for sid,lon,lat,label,mode,cap,origin in sorted(stops):
        x,y=WGS.transform(lon,lat)
        if origin=='station_fallback' and len(ent) and np.min(np.hypot(ent[:,0]-x,ent[:,1]-y))<=350:
            drop+=1;continue
        key=(round(lon,7),round(lat,7),mode,cap)
        if key in unique:continue
        unique.add(key);rows.append((sid,mode,cap,label,origin,lon,lat,graph.snap(x,y,STOP_SNAP)))
    print('Transit inventory after exact-coordinate dedup and rail fallback filtering:',len(rows),'rail station centroids excluded:',drop)
    return rows
def raster_population(raster,boundary):
    ds=gdal.Open(str(raster));gt=ds.GetGeoTransform();band=ds.GetRasterBand(1)
    if abs(gt[2])>1e-12 or abs(gt[4])>1e-12 or not gt[1]>0 or not gt[5]<0:raise ValueError('Expected north-up raster')
    srs=osr.SpatialReference();srs.ImportFromWkt(ds.GetProjection());check=osr.SpatialReference();check.ImportFromEPSG(4326)
    if not srs.IsGeographic():raise ValueError('Expected geographic raster')
    v=ogr.Open(str(boundary));ly=v.GetLayer();xmin,xmax,ymin,ymax=ly.GetExtent()
    x0=max(0,int(math.floor((xmin-gt[0])/gt[1])));x1=min(ds.RasterXSize,int(math.ceil((xmax-gt[0])/gt[1])))
    y0=max(0,int(math.floor((ymax-gt[3])/gt[5])));y1=min(ds.RasterYSize,int(math.ceil((ymin-gt[3])/gt[5])))
    arr=band.ReadAsArray(x0,y0,x1-x0,y1-y0).astype(float)
    mask=gdal.GetDriverByName('MEM').Create('',x1-x0,y1-y0,1,gdal.GDT_Byte)
    originx=gt[0]+gt[1]*x0;originy=gt[3]+gt[5]*y0
    mask.SetGeoTransform((originx,gt[1],0,originy,0,gt[5]));mask.SetProjection(ds.GetProjection())
    mask.GetRasterBand(1).Fill(0);gdal.RasterizeLayer(mask,[1],ly,burn_values=[1])
    m=mask.ReadAsArray().astype(bool)
    valid=m & np.isfinite(arr) & (arr>0)
    nd=band.GetNoDataValue()
    if nd is not None:valid &= (arr!=nd)
    rr,cc=np.nonzero(valid);values=arr[rr,cc];total=float(values.sum())
    if not total>0:raise ValueError('No positive population within district')
    scale=OFFICIAL/total
    if not .25<scale<4:raise ValueError('Implausible calibration scale; verify raster/boundary')
    rows=[]
    for r,c,p in zip(rr,cc,values):
        lon=originx+(c+.5)*gt[1];lat=originy+(r+.5)*gt[5]
        rows.append((f'P{r+y0}-{c+x0}',int(r+y0),int(c+x0),float(lon),float(lat),float(p),float(p*scale)))
    info={'raster_file':Path(raster).name,'sha256':sha256(raster),'raster_size':[ds.RasterXSize,ds.RasterYSize],
          'pixel_width_deg':gt[1],'pixel_height_deg':abs(gt[5]),'population_window':[x0,y0,x1-x0,y1-y0],
          'masked_pixel_count':int(m.sum()),'positive_cell_count':len(rows),'raw_worldpop_population':total,
          'adnks_total':OFFICIAL,'calibration_factor':scale,'calibrated_population':float(sum(z[6] for z in rows))}
    print('Population raster:',info)
    return rows,info
def sp_db(sp):
    return (None,None,None) if sp is None else (sp[0]+1,sp[1],sp[2])
def build_db(path,graph,stops,pop_rows,source):
    if path.exists():path.unlink()
    c=sqlite3.connect(path);c.executescript((HERE/'sql/schema.sql').read_text())
    ssrc='synthetic' if source=='synthetic' else 'osm';psrc='synthetic' if source=='synthetic' else 'worldpop_adnks';rsrc='synthetic' if source=='synthetic' else 'derived_observed'
    c.executemany('INSERT INTO network_node VALUES(?,?,?,?,?,?)',((int(n),float(graph.lon[i]),float(graph.lat[i]),float(graph.x[i]),float(graph.y[i]),ssrc) for i,n in enumerate(graph.ids)))
    c.executemany('INSERT INTO network_edge VALUES(?,?,?,?,?,?,?)',((i+1,way,int(graph.ids[u]),int(graph.ids[v]),highway,L,ssrc) for i,(u,v,L,way,highway) in enumerate(graph.edges)))
    c.executemany('INSERT INTO transit_stop VALUES(?,?,?,?,?,?,?,?,?,?,?)',((sid,mode,cap,label or None,origin,lon,lat,*sp_db(sp),ssrc) for sid,mode,cap,label,origin,lon,lat,sp in stops))
    routes={cap:graph.multi_source([(r[0],r[-1]) for r in stops if r[2]==cap]) for cap in ('low','high')}
    print('Dijkstra done:',path.name)
    p_buffer=[];a_buffer=[]
    for cid,r,col,lon,lat,p,cal in pop_rows:
        x,y=WGS.transform(lon,lat);sp=graph.snap(x,y,CELL_SNAP)
        p_buffer.append((cid,r,col,lon,lat,p,cal,*sp_db(sp),psrc))
        ls,ld=graph.distance(sp,routes['low']);hs,hd=graph.distance(sp,routes['high'])
        l=int(ld is not None and ld<=LOW);h=int(hd is not None and hd<=HIGH)
        status='unsnapped' if sp is None else 'unreachable' if ld is None and hd is None else 'routed'
        a_buffer.append((cid,ls,ld,hs,hd,l,h,max(l,h),status,rsrc))
    c.executemany('INSERT INTO population_cell VALUES(?,?,?,?,?,?,?,?,?,?,?)',p_buffer)
    c.executemany('INSERT INTO access_result VALUES(?,?,?,?,?,?,?,?,?,?)',a_buffer)
    c.commit();return c
def statements(path):
    q=''
    for line in path.read_text().splitlines(True):
        q+=line
        if sqlite3.complete_statement(q):yield q;q=''
def run_queries(c,folder):
    folder.mkdir(parents=True,exist_ok=True);result={}
    c.row_factory=sqlite3.Row
    for i,q in enumerate(statements(HERE/'sql/queries.sql'),1):
        a=c.execute(q);fields=[x[0] for x in a.description];rows=a.fetchall();result[f'Q{i}']=[dict(z) for z in rows]
        with (folder/f'Q{i}.csv').open('w',newline='',encoding='utf8') as f:
            w=csv.writer(f);w.writerow(fields);w.writerows(rows)
    (folder/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    return result
def verify(c,source,expected=None):
    c.row_factory=None;checks=[]
    def ck(name,v):
        if not v:raise AssertionError(name)
        checks.append('PASS | '+name)
    ck('Database integrity',c.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
    ck('No foreign key violations',not c.execute('PRAGMA foreign_key_check').fetchall())
    ck('One result per population cell',c.execute('SELECT COUNT(*) FROM population_cell').fetchone()==c.execute('SELECT COUNT(*) FROM access_result').fetchone())
    ck('All walking edge lengths positive',c.execute('SELECT COUNT(*) FROM network_edge WHERE length_m<=0').fetchone()[0]==0)
    ck('Population weights non-negative',c.execute('SELECT COUNT(*) FROM population_cell WHERE calibrated_population<0').fetchone()[0]==0)
    ck('Mode class flags equal thresholds',c.execute('SELECT COUNT(*) FROM access_result WHERE low_covered<>COALESCE(low_distance_m<=500,0) OR high_covered<>COALESCE(high_distance_m<=1000,0) OR any_covered<>MAX(low_covered,high_covered)').fetchone()[0]==0)
    ck('Null distance corresponds to null stop',c.execute('SELECT COUNT(*) FROM access_result WHERE (low_stop_id IS NULL)<>(low_distance_m IS NULL) OR (high_stop_id IS NULL)<>(high_distance_m IS NULL)').fetchone()[0]==0)
    ck('Nearest low and high stop capacity consistent',c.execute("SELECT COUNT(*) FROM access_result a LEFT JOIN transit_stop l ON a.low_stop_id=l.stop_id LEFT JOIN transit_stop h ON a.high_stop_id=h.stop_id WHERE l.capacity='high' OR h.capacity='low'").fetchone()[0]==0)
    ck('Snap offsets lie on assigned road edges',c.execute('SELECT COUNT(*) FROM population_cell p JOIN network_edge e ON p.snap_edge_id=e.edge_id WHERE p.offset_m>e.length_m+0.0001').fetchone()[0]==0 and c.execute('SELECT COUNT(*) FROM transit_stop p JOIN network_edge e ON p.snap_edge_id=e.edge_id WHERE p.offset_m>e.length_m+0.0001').fetchone()[0]==0)
    ck('Stop snapping limited to 150 m',c.execute('SELECT COUNT(*) FROM transit_stop WHERE connector_m>150.000001').fetchone()[0]==0)
    ck('Cell snapping limited to 200 m',c.execute('SELECT COUNT(*) FROM population_cell WHERE connector_m>200.000001').fetchone()[0]==0)
    if expected is not None:ck('Population calibration matches official district total',abs(c.execute('SELECT SUM(calibrated_population) FROM population_cell').fetchone()[0]-expected)<1e-4)
    counts=[]
    for t in ('network_node','network_edge','transit_stop','population_cell','access_result'):
        n=c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0];counts.append(n)
    if source=='synthetic':ck('Synthetic fixture >=200 rows in each of five tables',min(counts)>=200)
    else:ck('Production contains no synthetic rows',all(c.execute("SELECT COUNT(*) FROM "+t+" WHERE source='synthetic'").fetchone()[0]==0 for t in ('network_node','network_edge','transit_stop','population_cell','access_result')))
    ck('Network distance not below straight-line endpoint distance (1 m tolerance)',validate_distance_bound(c))
    return checks
def validate_distance_bound(c):
    # Both connector lengths and projected edge lengths are included, triangle inequality holds.
    for cap in ('low','high'):
        query=f'''SELECT p.longitude,p.latitude,s.longitude,s.latitude,a.{cap}_distance_m
             FROM access_result a JOIN population_cell p USING(cell_id)
             JOIN transit_stop s ON s.stop_id=a.{cap}_stop_id'''
        for x,y,xx,yy,d in c.execute(query):
            e,n=WGS.transform(x,y);ee,nn=WGS.transform(xx,yy)
            if d+1.0<math.hypot(ee-e,nn-n):return False
    return True
def fixture():
    # 20x20 orthogonal streets, same production schema, all explicitly fictional.
    import random
    rng=random.Random(RNG);nodes=[];edges=[];pop=[];stops=[]
    for i in range(20):
        for j in range(20):
            nid=i*20+j+1;x=500000+j*120;y=4400000+i*120;lon,lat=INV.transform(x,y)
            nodes.append((nid,lon,lat));p=rng.randint(5,300);pop.append((f'SYN{i:02}-{j:02}',i,j,lon,lat,p,p))
            if i<19:edges.append((len(edges)+1,nid,nid+20,'residential'))
            if j<19:edges.append((len(edges)+1,nid,nid+1,'residential'))
            if (i+j)%2==0:
                mode='bus' if i<10 else 'rail';cap='low' if mode=='bus' else 'high'
                stops.append((f'S{nid}',lon,lat,'Fictional stop',mode,cap,'synthetic'))
    graph=Graph(nodes,edges)
    st=stops_clean(stops,graph)
    con=build_db(HERE/'outputs/synthetic_fixture.sqlite',graph,st,pop,'synthetic')
    ck=verify(con,'synthetic')
    out=HERE/'outputs/synthetic_queries'
    res=run_queries(con,out);(out/'validation.txt').write_text('\n'.join(ck)+'\n')
    print('Fixture test',len(ck),'passed; Q7',res['Q7'])
    # Independent analytic test: nearest stop at edge midpoint, same edge exact.
    graph2=Graph([(1,*INV.transform(500000,4400000)),(2,*INV.transform(500100,4400000)),(3,*INV.transform(500200,4400000))],[(1,1,2,'residential'),(2,2,3,'residential')])
    route=graph2.multi_source([('a',graph2.snap(500040,4400000,5))]);sid,d=graph2.distance(graph2.snap(500080,4400000,5),route)
    assert sid=='a' and abs(d-40)<.001,(sid,d)
    sid,d=graph2.distance(graph2.snap(500150,4400000,5),route);assert sid=='a' and abs(d-110)<.001,(sid,d)
    with (out/'validation.txt').open('a') as f:f.write('PASS | Analytic known same-edge and two-edge shortest distances (40m and 110m)\n')
    con.close()
def production(raster,boundary,network):
    data=json.loads(Path(network).read_text());graph=Graph(data['nodes'],data['edges']);print('Prepared graph',len(graph.ids),len(graph.edges))
    stops=stops_clean(data['stops'],graph)
    pop,meta=raster_population(raster,boundary)
    c=build_db(HERE/'outputs/cankaya_access_2024.sqlite',graph,stops,pop,'real')
    checks=verify(c,'real',OFFICIAL);res=run_queries(c,HERE/'outputs/real_queries')
    meta.update({'network_nodes':len(graph.ids),'network_edges':len(graph.edges),'raw_stops':len(data['stops']),'retained_stops':len(stops),'threshold_low_m':LOW,'threshold_high_m':HIGH,'stop_snap_m':STOP_SNAP,'cell_snap_m':CELL_SNAP,'network_crs':'EPSG:32636','test_checks':len(checks),'network_bounds_wsen':data['bounds']})
    (HERE/'outputs/metadata.json').write_text(json.dumps(meta,indent=2));(HERE/'outputs/real_queries/validation.txt').write_text('\n'.join(checks)+'\n')
    print(json.dumps(res,indent=2));c.close()
def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['fixture','real']);p.add_argument('--raster');p.add_argument('--boundary',default=str(HERE/'data/cankaya_boundary_2024.geojson'));p.add_argument('--network',default=str(HERE/'data/osm_network_extract.json'))
    a=p.parse_args();(HERE/'outputs').mkdir(exist_ok=True)
    if a.mode=='fixture':fixture()
    else:
        if not a.raster:p.error('real mode requires --raster WorldPop2024 GeoTIFF')
        production(a.raster,a.boundary,a.network)
if __name__=='__main__':main()
