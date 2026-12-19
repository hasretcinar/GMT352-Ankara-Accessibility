"""Convert the archived Stations.json from the upstream repository to an OSM-only CSV.
The upstream station centre and neighbouring EGO stop codes are deliberately not exported.
"""
import csv,json,sys
from pathlib import Path
source=Path(sys.argv[1])
out=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).with_name('osm_rail_entrances.csv')
stations=json.loads(source.read_text(encoding='utf-8'))
with out.open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f); w.writerow(['entrance_id','station_code','label','latitude','longitude'])
 seen=set()
 for code,station in sorted(stations.items()):
  for i,e in enumerate(station['entrances'],1):
   pos=(e['lat'],e['lng'])
   if pos in seen: continue
   seen.add(pos)
   w.writerow([f'OSM-{code}-{i:02d}',code,e.get('name') or '',e['lat'],e['lng']])
 print(f'{len(seen)} unique entrance coordinates exported')
