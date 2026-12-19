"""OSM PBF reader, preserving true node-ID topology and original OSM IDs.
Only extracts a district plus routing buffer; supports raw and zlib PBF blobs.
"""
import struct, zlib, math, json, hashlib
from pathlib import Path
from collections import Counter
from pyproj import Transformer
# 2024 OSM source: BBBike extract Ankara; MD5 38b9f5785f84e038a947862a7ac90a16.
ALLOWED={'residential','living_street','pedestrian','footway','path','steps','track','service','unclassified','tertiary','secondary','primary','primary_link','secondary_link','tertiary_link','road','corridor'}
EXPLICIT={'yes','designated','permissive','official'}
def uvar(buf,i):
    n=0;s=0
    while True:
        b=buf[i];i+=1;n|=(b&127)<<s
        if b<128:return n,i
        s+=7
        if s>70:raise ValueError('bad protobuf varint')
def zig(n):return (n>>1)^-(n&1)
def signed(n):return n-(1<<64) if n&(1<<63) else n
def fields(buf):
    i=0
    while i<len(buf):
        v,i=uvar(buf,i);k=v>>3;w=v&7
        if w==0:x,i=uvar(buf,i)
        elif w==2:
            l,i=uvar(buf,i);x=buf[i:i+l];i+=l
        elif w==1:x=buf[i:i+8];i+=8
        elif w==5:x=buf[i:i+4];i+=4
        else:raise ValueError(f'Unsupported wire type {w}')
        yield k,w,x
def unpack(buf,sz=False):
    i=0
    while i<len(buf):
        x,i=uvar(buf,i);yield zig(x) if sz else x
def arr(fs,k,sz=False):
    a=[]
    for kk,w,v in fs:
        if kk==k:
            if w==2:a.extend(unpack(v,sz))
            elif w==0:a.append(zig(v) if sz else v)
    return a
def first(fs,k,default=None):
    return next((v for f,w,v in fs if f==k),default)
def tags(fs,st):
    return {st[k]:st[v] for k,v in zip(arr(fs,2),arr(fs,3))}
def blobs(p):
    with open(p,'rb') as f:
        while True:
            raw=f.read(4)
            if not raw:return
            if len(raw)!=4:raise ValueError('truncated PBF header')
            size=struct.unpack('>I',raw)[0]
            if size>65536:raise ValueError('excessive PBF header')
            h=list(fields(f.read(size)));typ=first(h,1).decode();n=first(h,3)
            b=list(fields(f.read(n)));blob=first(b,1)
            if blob is None:
                c=first(b,3)
                if c is None:raise ValueError('PBF uses unsupported compression')
                blob=zlib.decompress(c)
            if first(b,2,len(blob))!=len(blob):raise ValueError('PBF decompression size mismatch')
            if typ=='OSMData':yield blob
def walkable(t):
    h=t.get('highway','');foot=t.get('foot','')
    if h in {'construction','proposed','motorway','motorway_link','raceway','busway'} or t.get('area')=='yes':return False
    if foot in {'no','private','use_sidepath','customers','destination'}:return False
    if t.get('access') in {'no','private','customers','destination','delivery','agricultural','forestry'} and foot not in EXPLICIT:return False
    return h in ALLOWED or (h in {'cycleway','bridleway','trunk','trunk_link'} and foot in EXPLICIT)
def transit(t):
    rail=t.get('railway','');pt=t.get('public_transport','')
    if rail in {'subway_entrance','train_station_entrance'}:return ('rail','high','entrance')
    if rail=='tram_stop' or (t.get('tram')=='yes' and pt in {'platform','stop_position','station'}):return ('tram','low','stop')
    if t.get('highway')=='bus_stop' or (t.get('bus')=='yes' and pt in {'platform','stop_position'}):return ('bus','low','stop')
    if rail in {'station','halt'} and t.get('disused')!='yes' and t.get('abandoned')!='yes':
        return ('rail','high','station_fallback')
    if pt=='station' and (t.get('train')=='yes' or t.get('subway')=='yes' or t.get('light_rail')=='yes'):return ('rail','high','station_fallback')
    return None
def read(p,bounds):
    w,s,e,n=bounds; loc={}; node_stops={}; ways=[]; stop_ways=[]; counts=Counter()
    def in_bounds(y,x):return w<=x<=e and s<=y<=n
    for block in blobs(p):
        fs=list(fields(block));st=[v.decode('utf8','replace') for k,w,v in fields(first(fs,1)) if k==1];gran=first(fs,17,100)
        lato=signed(first(fs,19,0));lono=signed(first(fs,20,0))
        def coord(lat,lon):return ((lato+gran*lat)*1e-9,(lono+gran*lon)*1e-9)
        for k,w_,grp in fs:
            if k!=2:continue
            for kind,wire,b in fields(grp):
                g=list(fields(b))
                if kind==1: # simple node
                    nid=zig(first(g,1));y,x=coord(zig(first(g,8)),zig(first(g,9)))
                    if in_bounds(y,x):
                        loc[nid]=(x,y); tt=tags(g,st);m=transit(tt)
                        if m:node_stops[f'n{nid}']=(nid,x,y,tt,m)
                elif kind==2: # dense block, delta-coded ids, coordinates and packed tags
                    ids=arr(g,1,True);ys=arr(g,8,True);xs=arr(g,9,True);tk=arr(g,10)
                    if len(ids)!=len(ys) or len(ids)!=len(xs):raise ValueError('dense node array mismatch')
                    nid=y=x=0;ti=0
                    for di,dy,dx in zip(ids,ys,xs):
                        nid+=di;y+=dy;x+=dx;lat,lon=coord(y,x)
                        inside=in_bounds(lat,lon)
                        tt={}
                        while ti<len(tk) and tk[ti]!=0:
                            if inside:tt[st[tk[ti]]]=st[tk[ti+1]]
                            ti+=2
                        if ti<len(tk):ti+=1
                        if inside:
                            loc[nid]=(lon,lat);m=transit(tt)
                            if m:node_stops[f'n{nid}']=(nid,lon,lat,tt,m)
                elif kind==3:
                    wid=first(g,1);tt=tags(g,st);a=walkable(tt);m=transit(tt)
                    if not (a or m):continue
                    ref=0;refs=[]
                    for d in arr(g,8,True):ref+=d;refs.append(ref)
                    if a:ways.append((wid,tt['highway'],refs))
                    if m:stop_ways.append((wid,refs,tt,m))
    # network graph: use OSM IDs. Geometric crossings without shared OSM node stay disconnected.
    used=set();edges=[]
    for wid,h,refs in ways:
        for a,b in zip(refs,refs[1:]):
            if a==b or a not in loc or b not in loc:continue
            if loc[a]==loc[b]:continue
            used.update((a,b));edges.append((wid,a,b,h))
    stops=[]
    for k,(nid,x,y,t,m) in node_stops.items():
        stops.append((k,x,y,t.get('name',''),*m))
    for wid,refs,t,m in stop_ways:
        pts=[loc[z] for z in refs if z in loc]
        if pts and len(pts)==len(refs):
            # representative point of tagged stop/platform way, not a claimed entrance
            x=sum(z[0] for z in pts)/len(pts); y=sum(z[1] for z in pts)/len(pts)
            stops.append((f'w{wid}',x,y,t.get('name',''),*m))
    print('OSM bounded nodes',len(loc),'walk nodes',len(used),'edges',len(edges),'raw stop points',len(stops))
    return {k:loc[k] for k in used},edges,stops
def main():
    import argparse
    from osgeo import ogr
    p=argparse.ArgumentParser();p.add_argument('pbf');p.add_argument('boundary');p.add_argument('out');a=p.parse_args()
    ds=ogr.Open(a.boundary);ly=ds.GetLayer(0);xmin,xmax,ymin,ymax=ly.GetExtent()
    # 2.5–3.5km buffer is greater than both access thresholds; graph remains within study extract
    bounds=(xmin-.04,ymin-.03,xmax+.04,ymax+.03)
    points,edges,stops=read(a.pbf,bounds)
    # preserve both IDs, WGS84 coords and tags, no calculated distances yet
    path=Path(a.out);path.write_text(json.dumps({'source':'OpenStreetMap contributors','bounds':bounds,'nodes':[[k,*v] for k,v in sorted(points.items())],'edges':edges,'stops':stops},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    print('Extract saved',path, 'size',path.stat().st_size)
if __name__=='__main__':main()
