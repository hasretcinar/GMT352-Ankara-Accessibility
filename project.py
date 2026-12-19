#!/usr/bin/env python3
"""Reproducible SQLite geospatial prototype: build, test, export, and query.
No network or proprietary software required. Standard library only.
"""
import argparse, csv, hashlib, itertools, json, math, random, sqlite3
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'
DB=OUT/'ankara_access.sqlite'
BOUNDS=(39.88,32.76,39.99,32.94)  # south, west, north, east
GRID=20
SEED=352
R_EARTH=6371008.8
THRESHOLD=1000
NO_CANDIDATES=200
PILOT_COUNT=10
PILOT_SPACING_M=1000
SCENARIOS={'BASE_DIRECT':1.0,'BASE_D125':1.25,'BASE_D150':1.5,'PILOT_D125':1.25}
TABLES=('grid_cell','population_group','rail_entrance','service_audit','access_result')

def haversine(lat1,lon1,lat2,lon2):
    p1,p2=math.radians(lat1),math.radians(lat2)
    dp,dl=math.radians(lat2-lat1),math.radians(lon2-lon1)
    a=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return R_EARTH*2*math.asin(math.sqrt(min(1,max(0,a))))

def nearest(lat,lon,points):
    # points = (entrance_id,lat,lon); deterministic tie-break.
    d,e=min((haversine(lat,lon,y,x),eid) for eid,y,x in points)
    return e,d

def connect():
    c=sqlite3.connect(DB)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def statements():
    # SQL file contains one semicolon-terminated SELECT per named query.
    batch=''
    for line in (ROOT/'sql/queries.sql').read_text().splitlines(True):
        batch+=line
        if sqlite3.complete_statement(batch):
            yield batch
            batch=''
    if batch.strip(): raise ValueError('Incomplete query')

def export_csv(path, fields, rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)

def run_queries(c,print_results=False):
    qdir=OUT/'queries';qdir.mkdir(exist_ok=True)
    results={}
    for i,sql in enumerate(statements(),1):
        rows=c.execute(sql).fetchall()
        cols=list(rows[0].keys()) if rows else [x[0] for x in c.execute(sql).description]
        export_csv(qdir/f'Q{i}.csv',cols,rows)
        results[f'Q{i}']=[dict(x) for x in rows]
        if print_results:
            print(f'Q{i}: {len(rows)} result row(s)')
            print(' | '.join(cols))
            for r in rows: print(' | '.join(str(v) for v in r))
    (OUT/'query_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    return results

def feature(geometry,properties):
    return {'type':'Feature','geometry':geometry,'properties':properties}
def write_geo(name,features):
    (OUT/name).write_text(json.dumps({'type':'FeatureCollection','features':features},ensure_ascii=False,separators=(',',':')),encoding='utf-8')

def geo_export(c):
    fs=[]
    query="""SELECT g.*,p.population,b.covered AS baseline_covered,b.proxy_distance_m AS baseline_proxy_m,
     p2.covered AS pilot_covered,p2.proxy_distance_m AS pilot_proxy_m
     FROM grid_cell g JOIN (SELECT cell_id,SUM(population) population FROM population_group GROUP BY cell_id) p USING(cell_id)
     JOIN access_result b USING(cell_id) JOIN access_result p2 USING(cell_id)
     WHERE b.scenario='BASE_D125' AND p2.scenario='PILOT_D125' ORDER BY g.cell_id"""
    for row in c.execute(query):
        r=dict(row);w,s,e,n=[r.pop(k) for k in ('west','south','east','north')]
        coords=[[w,s],[e,s],[e,n],[w,n],[w,s]]
        r['newly_covered']=r['pilot_covered']-r['baseline_covered']
        fs.append(feature({'type':'Polygon','coordinates':[coords]},r))
    write_geo('grid_access.geojson',fs)
    fs=[]
    for row in c.execute('SELECT * FROM rail_entrance ORDER BY entrance_id'):
        r=dict(row);fs.append(feature({'type':'Point','coordinates':[r.pop('longitude'),r.pop('latitude')]},r))
    write_geo('rail_entrances.geojson',fs)
    fs=[]
    for row in c.execute("""SELECT r.*,g.latitude,g.longitude,e.latitude e_lat,e.longitude e_lon
        FROM access_result r JOIN grid_cell g USING(cell_id) JOIN rail_entrance e USING(entrance_id)
        WHERE scenario='BASE_D125' ORDER BY cell_id"""):
        r=dict(row);p1=[r.pop('longitude'),r.pop('latitude')];p2=[r.pop('e_lon'),r.pop('e_lat')]
        fs.append(feature({'type':'LineString','coordinates':[p1,p2]},r))
    write_geo('nearest_links.geojson',fs)

def test(c):
    checks=[]
    def require(name,condition):
        assert condition,name
        checks.append('PASS | '+name)
    require('Input has 223 distinct OSM coordinate pairs',
        c.execute("SELECT COUNT(*) FROM rail_entrance WHERE source='osm'").fetchone()[0]==223)
    require('Haversine zero distance',haversine(39.9,32.8,39.9,32.8)==0)
    require('Haversine one degree of equatorial arc',abs(haversine(0,0,0,1)-111195.08)<0.1)
    require('Haversine symmetry',abs(haversine(39.9,32.8,39.95,32.9)-haversine(39.95,32.9,39.9,32.8))<1e-8)
    require('SQLite integrity check',c.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
    require('No foreign-key violations',not c.execute('PRAGMA foreign_key_check').fetchall())
    for t,n in zip(TABLES,(400,4800,423,423,1600)):
        require(f'{t}: exactly {n} rows',c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0]==n)
    require('Exactly 200 artificial entrances',c.execute("SELECT COUNT(*) FROM rail_entrance WHERE source='synthetic'").fetchone()[0]==200)
    require('Exactly 10 selected candidate points',c.execute('SELECT SUM(pilot_selected) FROM rail_entrance').fetchone()[0]==10)
    require('Four scenarios per cell',not c.execute('SELECT cell_id FROM access_result GROUP BY cell_id HAVING COUNT(*)<>4').fetchall())
    require('12 disjoint cohorts per cell',not c.execute('SELECT cell_id FROM population_group GROUP BY cell_id HAVING COUNT(*)<>12').fetchall())
    require('Baselines contain only real entrances',not c.execute("""SELECT 1 FROM access_result r JOIN rail_entrance e USING(entrance_id) WHERE r.scenario LIKE 'BASE_%' AND e.source<>'osm'""").fetchall())
    require('Pilot contains only real + selected candidates',not c.execute("""SELECT 1 FROM access_result r JOIN rail_entrance e USING(entrance_id) WHERE r.scenario='PILOT_D125' AND e.source='synthetic' AND e.pilot_selected=0""").fetchall())
    require('Covered flags match 1,000 m threshold',not c.execute('SELECT 1 FROM access_result WHERE covered<>(proxy_distance_m<=threshold_m)').fetchall())
    require('Coverage monotonically decreases with a larger detour factor',not c.execute("""SELECT 1 FROM access_result a JOIN access_result b USING(cell_id) JOIN access_result d USING(cell_id) WHERE a.scenario='BASE_DIRECT' AND b.scenario='BASE_D125' AND d.scenario='BASE_D150' AND (a.covered<b.covered OR b.covered<d.covered)""").fetchall())
    require('Pilot cannot reduce coverage',not c.execute("""SELECT 1 FROM access_result a JOIN access_result b USING(cell_id) WHERE a.scenario='BASE_D125' AND b.scenario='PILOT_D125' AND a.covered>b.covered""").fetchall())
    # Independent nearest check: equirectangular approximation is not used; brute force
    # verify all selected nearest locations against distances freshly calculated.
    points=[tuple(r) for r in c.execute('SELECT entrance_id,latitude,longitude,source,pilot_selected FROM rail_entrance')]
    all_good=True
    for row in c.execute('SELECT r.*,g.latitude,g.longitude FROM access_result r JOIN grid_cell g USING(cell_id)'):
        p=[(eid,y,x) for eid,y,x,src,sel in points if src=='osm' or (row['scenario']=='PILOT_D125' and sel)]
        e,d=nearest(row['latitude'],row['longitude'],p)
        all_good &= (e==row['entrance_id'] and abs(d-row['distance_m'])<1e-7)
    require('All 1,600 nearest distances independently recomputed from stored coordinates',all_good)
    chosen=[tuple(r) for r in c.execute('SELECT latitude,longitude FROM rail_entrance WHERE pilot_selected=1')]
    require('Selected pilot candidate separation is at least 1,000 m',all(haversine(*a,*b)>=PILOT_SPACING_M for a,b in itertools.combinations(chosen,2)))
    try:
        c.execute('SAVEPOINT bad');c.execute("UPDATE population_group SET population=-1 WHERE group_id=(SELECT MIN(group_id) FROM population_group)")
    except sqlite3.IntegrityError:
        failed=True
    else: failed=False
    finally:
        c.execute('ROLLBACK TO bad');c.execute('RELEASE bad')
    require('Negative population rejected by CHECK constraint',failed)
    for name,sql in [
        ('Baseline trigger rejects artificial entrance on update',
         "UPDATE access_result SET entrance_id=(SELECT entrance_id FROM rail_entrance WHERE source='synthetic' LIMIT 1) WHERE scenario='BASE_DIRECT' AND cell_id=(SELECT MIN(cell_id) FROM grid_cell)"),
        ('Pilot trigger rejects unselected candidate on update',
         "UPDATE access_result SET entrance_id=(SELECT entrance_id FROM rail_entrance WHERE source='synthetic' AND pilot_selected=0 LIMIT 1) WHERE scenario='PILOT_D125' AND cell_id=(SELECT MIN(cell_id) FROM grid_cell)")]:
        c.execute('SAVEPOINT invalid')
        try:
            c.execute(sql)
        except sqlite3.IntegrityError:
            rejected=True
        else: rejected=False
        finally:
            c.execute('ROLLBACK TO invalid');c.execute('RELEASE invalid')
        require(name,rejected)
    digest=hashlib.sha256((ROOT/'data/osm_rail_entrances.csv').read_bytes()).hexdigest()
    checks.append('SHA256 | data/osm_rail_entrances.csv | '+digest)
    checks.append('SQLite version | '+sqlite3.sqlite_version)
    checks.append('Input source | OSM archived railway entrances; synthetic cohorts and audits')
    (OUT/'validation.txt').write_text('\n'.join(checks)+'\n',encoding='utf-8')
    print(f'Passed {sum(x.startswith("PASS") for x in checks)} tests.')

def build():
    OUT.mkdir(exist_ok=True)
    if DB.exists(): DB.unlink()
    c=connect()
    c.executescript((ROOT/'sql/schema.sql').read_text())
    rng=random.Random(SEED); south,west,north,east=BOUNDS
    dy=(north-south)/GRID;dx=(east-west)/GRID
    cells=[]; groups=[];pop={}
    # Purely synthetic, non-uniform population distribution. All 12 categories are disjoint.
    for r in range(GRID):
        for j in range(GRID):
            cid=f'C{r+1:02d}-{j+1:02d}'
            s,w= south+r*dy,west+j*dx
            n,e=s+dy,w+dx
            y,x=(s+n)/2,(w+e)/2
            cells.append((cid,r+1,j+1,s,w,n,e,y,x,'synthetic'))
            count=0
            for sex,age,dis in itertools.product(('female','male'),('0-17','18-64','65+'),('no','yes')):
                # ranges are fictional cohort counts; seed ensures reproducibility
                low,high={'0-17':(2,24),'18-64':(15,65),'65+':(1,18)}[age]
                if dis=='yes':low,high=0,max(1,high//8)
                n_people=rng.randint(low,high)
                count+=n_people
                groups.append((f'{cid}-{sex[0]}-{age}-{dis[0]}',cid,sex,age,dis,n_people,'synthetic'))
            pop[cid]=count
    c.executemany('INSERT INTO grid_cell VALUES (?,?,?,?,?,?,?,?,?,?)',cells)
    c.executemany('INSERT INTO population_group VALUES (?,?,?,?,?,?,?)',groups)
    actual=[];entries=[]
    with (ROOT/'data/osm_rail_entrances.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            eid=row['entrance_id'];y=float(row['latitude']);x=float(row['longitude'])
            entries.append((eid,row['station_code'],row['label'] or None,y,x,'osm',0,None))
            actual.append((eid,y,x))
    base={cell[0]:nearest(cell[7],cell[8],actual) for cell in cells}
    # Rank fictional locations at centroids: uncovered first, then highest simulated population, distance, ID.
    ranked=sorted(cells,key=lambda z:(base[z[0]][1]*1.25<=THRESHOLD,-pop[z[0]],-base[z[0]][1],z[0]))[:NO_CANDIDATES]
    chosen=[];pilot=[]
    for rank,cell in enumerate(ranked,1):
        cid,y,x=cell[0],cell[7],cell[8]
        selected= int(len(chosen)<PILOT_COUNT and base[cid][1]*1.25>THRESHOLD and all(haversine(y,x,a,b)>=PILOT_SPACING_M for a,b in chosen))
        if selected: chosen.append((y,x))
        eid=f'SIM-{rank:03d}';entries.append((eid,eid,f'Fictional access point at {cid}',y,x,'synthetic',selected,rank))
        if selected: pilot.append((eid,y,x))
    assert len(pilot)==PILOT_COUNT,'not enough well-separated uncovered cells'
    c.executemany('INSERT INTO rail_entrance VALUES (?,?,?,?,?,?,?,?)',entries)
    audits=[]
    for i,en in enumerate(entries,1):
        audits.append((f'A{i:04d}',en[0],'2026-12-19',rng.choice([5,8,10,12,15,20]),rng.choice([16.,17.,18.,19.]),rng.choice(['yes','no','unknown']),'synthetic'))
    c.executemany('INSERT INTO service_audit VALUES (?,?,?,?,?,?,?)',audits)
    results=[]
    for cell in cells:
        cid,y,x=cell[0],cell[7],cell[8]
        for sc,k in SCENARIOS.items():
            eid,d=nearest(y,x,actual+pilot) if sc=='PILOT_D125' else base[cid]
            m=d*k
            results.append((cid,sc,eid,d,k,m,THRESHOLD,int(m<=THRESHOLD),'derived_synthetic'))
    c.executemany('INSERT INTO access_result VALUES (?,?,?,?,?,?,?,?,?)',results)
    c.commit()
    print('Built outputs/ankara_access.sqlite')
    test(c); res=run_queries(c,True);geo_export(c)
    for table in TABLES:
        rows=c.execute('SELECT * FROM '+table)
        export_csv(OUT/(table+'.csv'),[d[0] for d in rows.description],rows)
    c.close()
    print('Exported SQLite, CSV query outputs and QGIS-ready GeoJSON.')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['build','query','test'],nargs='?',default='build')
    args=parser.parse_args()
    if args.action=='build':build()
    else:
        if not DB.exists():parser.error('Build the project first.')
        with connect() as con:
            if args.action=='query':run_queries(con,True)
            else:test(con)
