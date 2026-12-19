PRAGMA foreign_keys = ON;
CREATE TABLE grid_cell (
 cell_id TEXT PRIMARY KEY,
 row_no INTEGER NOT NULL CHECK(row_no BETWEEN 1 AND 20),
 col_no INTEGER NOT NULL CHECK(col_no BETWEEN 1 AND 20),
 south REAL NOT NULL, west REAL NOT NULL, north REAL NOT NULL, east REAL NOT NULL,
 latitude REAL NOT NULL CHECK(latitude BETWEEN -90 AND 90),
 longitude REAL NOT NULL CHECK(longitude BETWEEN -180 AND 180),
 source TEXT NOT NULL DEFAULT 'synthetic' CHECK(source='synthetic'),
 UNIQUE(row_no,col_no),
 CHECK(south<latitude AND latitude<north AND west<longitude AND longitude<east)
);
CREATE TABLE population_group (
 group_id TEXT PRIMARY KEY,
 cell_id TEXT NOT NULL REFERENCES grid_cell(cell_id),
 sex TEXT NOT NULL CHECK(sex IN ('female','male')),
 age_group TEXT NOT NULL CHECK(age_group IN ('0-17','18-64','65+')),
 disability TEXT NOT NULL CHECK(disability IN ('yes','no')),
 population INTEGER NOT NULL CHECK(population>=0),
 source TEXT NOT NULL CHECK(source='synthetic'),
 UNIQUE(cell_id,sex,age_group,disability)
);
CREATE TABLE rail_entrance (
 entrance_id TEXT PRIMARY KEY,
 station_code TEXT NOT NULL,
 label TEXT,
 latitude REAL NOT NULL CHECK(latitude BETWEEN -90 AND 90),
 longitude REAL NOT NULL CHECK(longitude BETWEEN -180 AND 180),
 source TEXT NOT NULL CHECK(source IN ('osm','synthetic')),
 pilot_selected INTEGER NOT NULL CHECK(pilot_selected IN (0,1)),
 candidate_rank INTEGER,
 CHECK((source='osm' AND pilot_selected=0 AND candidate_rank IS NULL) OR
       (source='synthetic' AND candidate_rank IS NOT NULL AND candidate_rank BETWEEN 1 AND 200)),
 UNIQUE(latitude,longitude)
);
CREATE TABLE service_audit (
 audit_id TEXT PRIMARY KEY,
 entrance_id TEXT NOT NULL REFERENCES rail_entrance(entrance_id),
 audit_date TEXT NOT NULL,
 headway_min INTEGER NOT NULL CHECK(headway_min>0),
 operating_hours REAL NOT NULL CHECK(operating_hours BETWEEN 0 AND 24),
 step_free TEXT NOT NULL CHECK(step_free IN ('yes','no','unknown')),
 source TEXT NOT NULL CHECK(source='synthetic'),
 UNIQUE(entrance_id,audit_date)
);
CREATE TABLE access_result (
 cell_id TEXT NOT NULL REFERENCES grid_cell(cell_id),
 scenario TEXT NOT NULL CHECK(scenario IN ('BASE_DIRECT','BASE_D125','BASE_D150','PILOT_D125')),
 entrance_id TEXT NOT NULL REFERENCES rail_entrance(entrance_id),
 distance_m REAL NOT NULL CHECK(distance_m>=0),
 detour_factor REAL NOT NULL CHECK(detour_factor IN (1.0,1.25,1.5)),
 proxy_distance_m REAL NOT NULL CHECK(proxy_distance_m>=distance_m),
 threshold_m INTEGER NOT NULL CHECK(threshold_m=1000),
 covered INTEGER NOT NULL CHECK(covered IN (0,1)),
 source TEXT NOT NULL CHECK(source='derived_synthetic'),
 PRIMARY KEY(cell_id,scenario),
 CHECK(ABS(proxy_distance_m-distance_m*detour_factor)<0.0001),
 CHECK(covered=(proxy_distance_m<=threshold_m)),
 CHECK((scenario='BASE_DIRECT' AND detour_factor=1) OR
       (scenario IN ('BASE_D125','PILOT_D125') AND detour_factor=1.25) OR
       (scenario='BASE_D150' AND detour_factor=1.5))
);
CREATE UNIQUE INDEX idx_candidate_rank ON rail_entrance(candidate_rank) WHERE candidate_rank IS NOT NULL;
CREATE INDEX idx_groups_cell ON population_group(cell_id);
CREATE INDEX idx_entrance_source ON rail_entrance(source,pilot_selected);
CREATE INDEX idx_audit_entry ON service_audit(entrance_id);
CREATE INDEX idx_results_scenario ON access_result(scenario,covered);
CREATE INDEX idx_results_entrance ON access_result(entrance_id);
CREATE TRIGGER no_synthetic_baseline BEFORE INSERT ON access_result
WHEN NEW.scenario LIKE 'BASE_%' AND
  (SELECT source FROM rail_entrance WHERE entrance_id=NEW.entrance_id)<>'osm'
BEGIN SELECT RAISE(ABORT,'Baseline must use real OSM entrances'); END;
CREATE TRIGGER pilot_selected_only BEFORE INSERT ON access_result
WHEN NEW.scenario='PILOT_D125' AND
 (SELECT source='synthetic' AND pilot_selected=0 FROM rail_entrance WHERE entrance_id=NEW.entrance_id)
BEGIN SELECT RAISE(ABORT,'Pilot cannot use unselected candidates'); END;

CREATE TRIGGER no_synthetic_baseline_update BEFORE UPDATE OF scenario,entrance_id ON access_result
WHEN NEW.scenario LIKE 'BASE_%' AND
 (SELECT source FROM rail_entrance WHERE entrance_id=NEW.entrance_id)<>'osm'
BEGIN SELECT RAISE(ABORT,'Baseline must use real OSM entrances'); END;
CREATE TRIGGER pilot_selected_only_update BEFORE UPDATE OF scenario,entrance_id ON access_result
WHEN NEW.scenario='PILOT_D125' AND
 (SELECT source='synthetic' AND pilot_selected=0 FROM rail_entrance WHERE entrance_id=NEW.entrance_id)
BEGIN SELECT RAISE(ABORT,'Pilot cannot use unselected candidates'); END;
