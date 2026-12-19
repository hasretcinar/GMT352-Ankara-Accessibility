-- Q1 official district total and accessible-population model estimate
SELECT COUNT(*) AS occupied_cells, ROUND(SUM(p.input_population),2) AS worldpop_total,
 ROUND(SUM(p.calibrated_population),2) AS calibrated_total,
 ROUND(SUM(p.calibrated_population*a.any_covered),2) AS estimated_covered,
 ROUND(100*SUM(p.calibrated_population*a.any_covered)/SUM(p.calibrated_population),2) AS covered_pct
FROM population_cell p JOIN access_result a USING(cell_id);
-- Q2 disjoint mode accessibility categories; no double counting
SELECT CASE WHEN low_covered=1 AND high_covered=1 THEN 'both'
 WHEN low_covered=1 THEN 'low_only' WHEN high_covered=1 THEN 'high_only'
 ELSE 'neither' END AS category, COUNT(*) AS cells,
 ROUND(SUM(calibrated_population),2) AS estimated_population
FROM access_result JOIN population_cell USING(cell_id)
GROUP BY category ORDER BY category;
-- Q3 low- and high-capacity access distance distributions and cumulative thresholds
SELECT 'low' AS capacity, ROUND(SUM(calibrated_population*COALESCE(low_distance_m<=500,0)),2) AS within_500_m,
 ROUND(SUM(calibrated_population*COALESCE(low_distance_m<=1000,0)),2) AS within_1000_m,
 ROUND(SUM(calibrated_population*COALESCE(low_distance_m<=1500,0)),2) AS within_1500_m
FROM access_result JOIN population_cell USING(cell_id)
UNION ALL SELECT 'high',ROUND(SUM(calibrated_population*COALESCE(high_distance_m<=500,0)),2),
 ROUND(SUM(calibrated_population*COALESCE(high_distance_m<=1000,0)),2),
 ROUND(SUM(calibrated_population*COALESCE(high_distance_m<=1500,0)),2)
FROM access_result JOIN population_cell USING(cell_id);
-- Q4 heavily populated underserved cells
SELECT p.cell_id,ROUND(p.latitude,6) AS latitude,ROUND(p.longitude,6) AS longitude,
 ROUND(p.calibrated_population,2) AS estimated_population,ROUND(a.low_distance_m,1) AS low_m,
 ROUND(a.high_distance_m,1) AS high_m,a.status
FROM population_cell p JOIN access_result a USING(cell_id)
WHERE any_covered=0 ORDER BY calibrated_population DESC,cell_id LIMIT 10;
-- Q5 audited source inventory & snapped stops
SELECT mode,capacity,COUNT(*) AS mapped_stop_count,COUNT(snap_edge_id) AS snapped_count,
 COUNT(*)-COUNT(snap_edge_id) AS unsnapped,ROUND(AVG(connector_m),1) AS mean_connector_m
FROM transit_stop GROUP BY mode,capacity ORDER BY mode;
-- Q6 network/model reachability, source quality and population impact
SELECT status,COUNT(*) AS cells,ROUND(SUM(calibrated_population),2) AS estimated_population,
 ROUND(AVG(connector_m),1) AS mean_cell_connector_m
FROM access_result JOIN population_cell USING(cell_id) GROUP BY status;
-- Q7 record counts and synthetic-fixture coverage
SELECT 'network_node' AS entity,COUNT(*) AS rows_total,SUM(source='synthetic') AS artificial_rows FROM network_node
UNION ALL SELECT 'network_edge',COUNT(*),SUM(source='synthetic') FROM network_edge
UNION ALL SELECT 'transit_stop',COUNT(*),SUM(source='synthetic') FROM transit_stop
UNION ALL SELECT 'population_cell',COUNT(*),SUM(source='synthetic') FROM population_cell
UNION ALL SELECT 'access_result',COUNT(*),SUM(source='synthetic') FROM access_result;
