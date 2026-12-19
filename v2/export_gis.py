"""Export georeferenced rasters, stop locations and verifiable network route examples."""
import argparse, json, sqlite3, math
from pathlib import Path
from osgeo import gdal,ogr
import numpy as np
from network_analysis import Graph,stops_clean,WGS,INV,HERE,STOP_SNAP,CELL_SNAP
def feature(geom,props):return {'type':'Feature','geometry':geom,'properties':props}
def writegeo(path,features):path.write_text(json.dumps({'type':'FeatureCollection','features':features},ensure_ascii=False,separators=(',',':')),encoding='utf8')
def export_rasters(con,raw):
    m=json.loads((HERE/'outputs/metadata.json').read_text());x0,y0,nx,ny=m['population_window']
    src=gdal.Open(str(raw));gt=src.GetGeoTransform();g=(gt[0]+x0*gt[1],gt[1],0,gt[3]+y0*gt[5],0,gt[5]);wkt=src.GetProjection()
    rb=src.GetRasterBand(1);arr=rb.ReadAsArray(x0,y0,nx,ny).astype(np.float32)
    ods=ogr.Open(str(HERE/'data/cankaya_boundary_2024.geojson'));ly=ods.GetLayer(0)
    mask=gdal.GetDriverByName('MEM').Create('',nx,ny,1,gdal.GDT_Byte);mask.SetGeoTransform(g);mask.SetProjection(wkt);mask.GetRasterBand(1).Fill(0)
    gdal.RasterizeLayer(mask,[1],ly,burn_values=[1]);valid=mask.ReadAsArray().astype(bool);arr[~valid]=-99999
    def write(name,values,typ,nd):
        dst=gdal.GetDriverByName('GTiff').Create(str(HERE/'data'/name if name.startswith('worldpop') else HERE/'outputs'/name),nx,ny,1,typ,options=['COMPRESS=DEFLATE','TILED=YES']);dst.SetGeoTransform(g);dst.SetProjection(wkt);dst.GetRasterBand(1).SetNoDataValue(nd);dst.GetRasterBand(1).WriteArray(values);dst.FlushCache();dst=None
    write('worldpop_cankaya_original_2024.tif',arr,gdal.GDT_Float32,-99999)
    pop=np.full((ny,nx),-99999,dtype=np.float32);cov=np.full((ny,nx),255,dtype=np.uint8)
    for row,col,val,low,high in con.execute('SELECT raster_row,raster_col,calibrated_population,low_covered,high_covered FROM population_cell JOIN access_result USING(cell_id)'):
        pop[row-y0,col-x0]=val;cov[row-y0,col-x0]=low+2*high
    write('calibrated_population_2024.tif',pop,gdal.GDT_Float32,-99999)
    write('network_access_class_2024.tif',cov,gdal.GDT_Byte,255)
    m['cropped_geotransform']=g;m['class_codes']={'0':'neither','1':'low_only','2':'high_only','3':'both','255':'nodata/zero populated cell'}
    (HERE/'outputs/metadata.json').write_text(json.dumps(m,indent=2))
def trace(graph,sp,routes,origin_xy,stop_xy,stop_id,d_expected):
    # Determine winning endpoint or direct same-edge segment, then descend Dijkstra distances.
    e,off,co=sp;u,v,L,*_=graph.edges[e];dd,owner,same=routes
    opts=[]
    if owner[u]==stop_id:opts.append((float(dd[u])+off+co,'u',u,None))
    if owner[v]==stop_id:opts.append((float(dd[v])+L-off+co,'v',v,None))
    for o,con,sid in same.get(e,()):
        if sid==stop_id:opts.append((abs(o-off)+con+co,'direct',None,o))
    d,kind,node,targetoff=min(opts,key=lambda x:x[0]);assert abs(d-d_expected)<1e-4,(d,d_expected)
    def point(eid,o):
        a,b,ll,*_=graph.edges[eid];t=o/ll
        return (float(graph.x[a]+t*(graph.x[b]-graph.x[a])),float(graph.y[a]+t*(graph.y[b]-graph.y[a])))
    path=[point(e,off)]
    if kind=='direct':path.append(point(e,targetoff))
    else:
        seed=None
        # chosen stop may be on any graph edge; identify projection from same_edge dictionary.
        for se,triples in same.items():
            for so,sc,sid in triples:
                if sid==stop_id:seed=(se,so,sc);break
            if seed:break
        assert seed
        se,so,sc=seed;su,sv,SL,*_=graph.edges[se]
        for i in range(len(graph.ids)):
            path.append((float(graph.x[node]),float(graph.y[node])))
            if (node==su and abs(float(dd[node])-(so+sc))<1e-5) or (node==sv and abs(float(dd[node])-(SL-so+sc))<1e-5):
                path.append(point(se,so));break
            options=[v2 for v2,el in graph.adj[node] if owner[v2]==stop_id and dd[v2]<dd[node] and abs((dd[v2]+el)-dd[node])<1e-5]
            if not options:raise ValueError(f'Cannot trace {stop_id} at graph node {node}')
            node=min(options)
        else:raise ValueError('trace did not terminate')
    full=[origin_xy]+path+[stop_xy];actual=sum(math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(full,full[1:]))
    if abs(actual-d_expected)>.03:raise ValueError(f'Trace geometry mismatch {actual} {d_expected}')
    return [[*INV.transform(*xy)] for xy in full],[[*INV.transform(*xy)] for xy in path],actual
def export_points_and_paths(con):
    con.row_factory=sqlite3.Row
    features=[]
    for row in con.execute('SELECT * FROM transit_stop'):
        d=dict(row);x=d.pop('longitude');y=d.pop('latitude');features.append(feature({'type':'Point','coordinates':[x,y]},d))
    writegeo(HERE/'outputs/transport_stops.geojson',features)
    data=json.loads((HERE/'data/osm_network_extract.json').read_text());graph=Graph(data['nodes'],data['edges'])
    stops=stops_clean(data['stops'],graph)
    st={r[0]:r for r in stops}
    routes={cap:graph.multi_source([(r[0],r[-1]) for r in stops if r[2]==cap]) for cap in ('low','high')}
    # three priority gap cells + two high-population covered cells; low/high route examples
    samples=con.execute("""SELECT p.*,a.low_stop_id,a.low_distance_m,a.high_stop_id,a.high_distance_m,a.any_covered
       FROM population_cell p JOIN access_result a USING(cell_id)
       WHERE a.status='routed' AND a.low_stop_id IS NOT NULL AND a.high_stop_id IS NOT NULL
       ORDER BY a.any_covered, p.calibrated_population DESC LIMIT 3""").fetchall()
    samples+=con.execute("""SELECT p.*,a.low_stop_id,a.low_distance_m,a.high_stop_id,a.high_distance_m,a.any_covered
       FROM population_cell p JOIN access_result a USING(cell_id)
       WHERE a.any_covered=1 AND a.low_stop_id IS NOT NULL AND a.high_stop_id IS NOT NULL
       ORDER BY p.calibrated_population DESC LIMIT 2""").fetchall()
    paths=[];summary=[]
    for row in samples:
        p=tuple(WGS.transform(row['longitude'],row['latitude']));sp=graph.snap(*p,CELL_SNAP)
        for cap in ('low','high'):
            sid=row[cap+'_stop_id'];dist=row[cap+'_distance_m'];stop=st[sid];xy=tuple(WGS.transform(stop[5],stop[6]))
            coords,net,actual=trace(graph,sp,routes[cap],p,xy,sid,dist)
            props={'cell_id':row['cell_id'],'capacity':cap,'stop_id':sid,'stop_mode':stop[1],'distance_m':dist,'geometry_length_m':actual,'cell_connector_m':sp[2],'stop_connector_m':stop[-1][2],'estimated_population':row['calibrated_population'],'threshold_m':500 if cap=='low' else 1000}
            paths.append(feature({'type':'LineString','coordinates':coords},dict(props,geometry_type='network_plus_connectors')))
            paths.append(feature({'type':'LineString','coordinates':net},dict(props,geometry_type='mapped_walk_network')))
            summary.append(props)
    writegeo(HERE/'outputs/sample_walk_routes.geojson',paths)
    (HERE/'outputs/route_examples.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False))
    with (HERE/'outputs/real_queries/validation.txt').open('a') as f:f.write(f'PASS | {len(summary)} reconstructed route polyline lengths equal SQL shortest-path distance (0.03 m tolerance)\n')
    print('Reconstructed',len(summary),'routes, validated geometry vs Dijkstra')
def main():
    p=argparse.ArgumentParser();p.add_argument('raster');a=p.parse_args();c=sqlite3.connect(HERE/'outputs/cankaya_access_2024.sqlite')
    export_rasters(c,a.raster);export_points_and_paths(c);c.close()
if __name__=='__main__':main()
