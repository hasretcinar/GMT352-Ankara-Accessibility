PRAGMA foreign_keys=ON;
CREATE TABLE network_node (
 node_id INTEGER PRIMARY KEY, longitude REAL NOT NULL, latitude REAL NOT NULL,
 x_m REAL NOT NULL, y_m REAL NOT NULL, source TEXT NOT NULL CHECK(source IN ('osm','synthetic')),
 CHECK(longitude BETWEEN -180 AND 180), CHECK(latitude BETWEEN -90 AND 90)
);
CREATE TABLE network_edge (
 edge_id INTEGER PRIMARY KEY, osm_way_id INTEGER NOT NULL,
 from_node INTEGER NOT NULL REFERENCES network_node(node_id),
 to_node INTEGER NOT NULL REFERENCES network_node(node_id),
 highway TEXT NOT NULL, length_m REAL NOT NULL CHECK(length_m>0),
 source TEXT NOT NULL CHECK(source IN ('osm','synthetic')),
 CHECK(from_node<>to_node)
);
CREATE TABLE transit_stop (
 stop_id TEXT PRIMARY KEY, mode TEXT NOT NULL CHECK(mode IN ('bus','tram','rail')),
 capacity TEXT NOT NULL CHECK(capacity IN ('low','high')), label TEXT,
 origin_type TEXT NOT NULL, longitude REAL NOT NULL, latitude REAL NOT NULL,
 snap_edge_id INTEGER REFERENCES network_edge(edge_id), offset_m REAL, connector_m REAL,
 source TEXT NOT NULL CHECK(source IN ('osm','synthetic')),
 CHECK((snap_edge_id IS NULL AND offset_m IS NULL AND connector_m IS NULL) OR
       (snap_edge_id IS NOT NULL AND offset_m>=0 AND connector_m>=0)),
 CHECK((mode='rail' AND capacity='high') OR (mode IN ('bus','tram') AND capacity='low'))
);
CREATE TABLE population_cell (
 cell_id TEXT PRIMARY KEY, raster_row INTEGER NOT NULL, raster_col INTEGER NOT NULL,
 longitude REAL NOT NULL, latitude REAL NOT NULL,
 input_population REAL NOT NULL CHECK(input_population>=0),
 calibrated_population REAL NOT NULL CHECK(calibrated_population>=0),
 snap_edge_id INTEGER REFERENCES network_edge(edge_id), offset_m REAL, connector_m REAL,
 source TEXT NOT NULL CHECK(source IN ('worldpop_adnks','synthetic')),
 UNIQUE(raster_row,raster_col),
 CHECK((snap_edge_id IS NULL AND offset_m IS NULL AND connector_m IS NULL) OR
       (snap_edge_id IS NOT NULL AND offset_m>=0 AND connector_m>=0))
);
CREATE TABLE access_result (
 cell_id TEXT PRIMARY KEY REFERENCES population_cell(cell_id),
 low_stop_id TEXT REFERENCES transit_stop(stop_id), low_distance_m REAL,
 high_stop_id TEXT REFERENCES transit_stop(stop_id), high_distance_m REAL,
 low_covered INTEGER NOT NULL CHECK(low_covered IN(0,1)),
 high_covered INTEGER NOT NULL CHECK(high_covered IN(0,1)),
 any_covered INTEGER NOT NULL CHECK(any_covered IN(0,1)),
 status TEXT NOT NULL CHECK(status IN ('routed','unreachable','unsnapped')),
 source TEXT NOT NULL CHECK(source IN ('derived_observed','synthetic')),
 CHECK((low_stop_id IS NULL AND low_distance_m IS NULL) OR (low_stop_id IS NOT NULL AND low_distance_m>=0)),
 CHECK((high_stop_id IS NULL AND high_distance_m IS NULL) OR (high_stop_id IS NOT NULL AND high_distance_m>=0)),
 CHECK(low_covered=COALESCE(low_distance_m<=500,0)),
 CHECK(high_covered=COALESCE(high_distance_m<=1000,0)),
 CHECK(any_covered=MAX(low_covered,high_covered))
);
CREATE INDEX idx_edge_nodes ON network_edge(from_node,to_node);
CREATE INDEX idx_stop_capacity ON transit_stop(capacity);
CREATE INDEX idx_access_coverage ON access_result(any_covered,status);
