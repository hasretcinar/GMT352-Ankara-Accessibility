# Çankaya 2024 — walking accessibility to public transport
**GMT352 GIS final project | Hasret Eray Çınar, 2200674023 | Hacettepe University**

Version 2 (19 December 2026) supersedes the synthetic-demand and straight-line rail-only prototype. It uses the 2024 Çankaya boundary and walking topology from OpenStreetMap, actual 2024 district population (TÜİK ADNKS), and WorldPop 2024 constrained gridded population estimates. It estimates SDG 11.2.1-style access, not official SDG statistics.

## Results
| Indicator | Value |
|---|---:|
| ADNKS Çankaya residents (2024) | 947,330 |
| WorldPop positive cells | 28,042 |
| WorldPop raw sum | 961,842.27 |
| calibration factor | 0.9849120075 |
| estimated residents covered by bus/tram within 500 m OR rail within 1,000 m | 649,534.35 (68.56%) |
| outside both thresholds, including unresolved | 297,795.65 (31.44%) |
| real database rows, five tables | 627,859 |
| independent artificial fixture rows | 2,160 |

Data are spatial models and a historic OSM snapshot, not field-measured individual access. Bus/tram is treated as lower capacity and rail as higher capacity; no frequency, fare, pedestrian safety, step-free or demographic verification; the district is not the official UN urban extent. No invented data are mixed into production.

## Run
Use Python 3 with GDAL/OGR, numpy and pyproj, plus matplotlib for the figures; GDAL version must match the Python bindings. On Ubuntu: `sudo apt install python3-gdal python3-numpy python3-pyproj python3-matplotlib gdal-bin`. QGIS users can open the GIS layers and SQLite directly. Commands below run from this directory.
1. Download the original WorldPop raster from [source](https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2024/TUR/v1/100m/constrained/tur_pop_2024_CN_100m_R2025A_v1.tif) and the OSM [PBF](https://github.com/atesahmet0/Ankara-Open-Street-Map/blob/main/ankara.osm.pbf). Exact checksum and provenance: docs/SOURCES.md. In the complete ZIP the OSM extract and PBF are included; original full Türkiye raster is a separately supplied input. A masked source subset is included for GIS inspection.
2. If rebuilding the boundary/graph (existing GeoJSON included):
   ```sh
   ogr2ogr -f GeoJSON data/cankaya_boundary_2024.geojson data/ankara.osm.pbf multipolygons -where "osm_id = '1812321'" -select osm_id,name
   python3 osm_extract.py data/ankara.osm.pbf data/cankaya_boundary_2024.geojson data/osm_network_extract.json
   ```
3. Run:
   ```sh
   python3 network_analysis.py fixture
   python3 network_analysis.py real --raster /path/tur_pop_2024_CN_100m_R2025A_v1.tif
   python3 export_gis.py /path/tur_pop_2024_CN_100m_R2025A_v1.tif
   python3 plot_results.py
   ```
4. Inspect SQL in `sql/queries.sql`, results in `outputs/real_queries/` and separate artificial tests in `outputs/synthetic_queries/`. `outputs/cankaya_access_2024.sqlite` is the production DB; `outputs/synthetic_fixture.sqlite` is fictional. The repository offers compressed production database parts if present; use `restore_database.py` to reconstruct with SHA256 check. The complete ZIP contains the SQLite file directly.
5. QGIS: add GeoJSON boundary/stops/sample routes and GeoTIFF calibrated_population/network_access_class. Reproject display to EPSG:32636; raster classes 0 neither; 1 low only; 2 high only; 3 both; 255 no data. Open SQLite in DB Browser or QGIS DB Manager. No post-processing in QGIS is necessary to obtain the numbers.

## Project documentation
- docs/W1.md — SDG, problem, legal/ethical, requirements I
- docs/W2.md — requirements II, ER and UML
- docs/W3.md — database, artificial fixture, seven SQL queries, validation
- docs/SOURCES.md — sources, dates, exact methods and caveats
- diagrams/ — editable source and rendered diagrams
- docs/ — English 10-page final report and detailed Turkish technical report
- outputs/ — figures, spatial layers, query results, logs, fixtures.
W1 and W2 deadlines had passed when work began on 19 December; no retroactive commit dating. W3: 22 December; submission: 27 December at 23:59. Private repository access and HADİ submission remain the student's responsibility.

© OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright. WorldPop attribution and source details in docs/SOURCES.md.

## GitHub storage note
All thirteen compressed database parts are present in outputs; from v2 run `python3 restore_database.py` to recreate the production SQLite file and verify its SHA256. The raw PBF and graph JSON are supplied in the separate complete ZIP, not duplicated here. Download the PBF into `data/ankara.osm.pbf` from its pinned source and run the commands above for a repeat calculation. The original full Türkiye raster is supplied separately; the clipped WorldPop source subset, GIS outputs, full database, and synthetic fixture are included here.
