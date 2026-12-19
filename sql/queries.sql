-- Q1: Population-weighted rail access proxy; compare detour sensitivities and pilot.
WITH p AS (SELECT cell_id,SUM(population) AS n FROM population_group GROUP BY cell_id)
SELECT r.scenario, COUNT(*) AS cells, SUM(p.n) AS sample_population,
 SUM(p.n*r.covered) AS covered_population,
 ROUND(100.0*SUM(p.n*r.covered)/SUM(p.n),2) AS coverage_pct
FROM access_result r JOIN p USING(cell_id)
GROUP BY r.scenario
ORDER BY CASE r.scenario WHEN 'BASE_DIRECT' THEN 1 WHEN 'BASE_D125' THEN 2 WHEN 'BASE_D150' THEN 3 ELSE 4 END;

-- Q2: Equity: disaggregate the baseline 1.25 scenario without double-counting.
SELECT g.sex,g.age_group,g.disability,SUM(g.population) AS sample_population,
 SUM(g.population*r.covered) AS covered_population,
 ROUND(100.0*SUM(g.population*r.covered)/SUM(g.population),2) AS coverage_pct
FROM population_group g JOIN access_result r USING(cell_id)
WHERE r.scenario='BASE_D125'
GROUP BY g.sex,g.age_group,g.disability ORDER BY coverage_pct, g.sex,g.age_group,g.disability;

-- Q3: Priority screening: 10 uncovered cells with highest fictional group demand.
SELECT c.cell_id,ROUND(c.latitude,6) AS lat,ROUND(c.longitude,6) AS lon,
 SUM(g.population) AS sample_population,
 SUM(CASE WHEN g.age_group='65+' OR g.disability='yes' THEN g.population ELSE 0 END) AS priority_population,
 ROUND(r.proxy_distance_m,0) AS proxy_m
FROM grid_cell c JOIN population_group g USING(cell_id)
JOIN access_result r USING(cell_id)
WHERE r.scenario='BASE_D125' AND r.covered=0
GROUP BY c.cell_id ORDER BY sample_population DESC,c.cell_id LIMIT 10;

-- Q4: Demand assigned to the closest real entrance (not observed ridership).
WITH p AS (SELECT cell_id,SUM(population) AS n FROM population_group GROUP BY cell_id)
SELECT e.entrance_id,e.station_code,COALESCE(e.label,'') AS label,
 COUNT(*) AS assigned_cells,SUM(p.n) AS assigned_population,
 SUM(p.n*r.covered) AS covered_population
FROM access_result r JOIN p USING(cell_id)
JOIN rail_entrance e USING(entrance_id)
WHERE r.scenario='BASE_D125' AND e.source='osm'
GROUP BY e.entrance_id ORDER BY assigned_population DESC,e.entrance_id LIMIT 10;

-- Q5: Operational quality illustration using simulated, NOT observed, audits.
WITH p AS (SELECT cell_id,SUM(population) AS n FROM population_group GROUP BY cell_id)
SELECT a.step_free,COUNT(DISTINCT r.entrance_id) AS assigned_entrances,
 SUM(p.n) AS assigned_covered_population,
 ROUND(AVG(a.headway_min),1) AS cell_mean_simulated_headway_min
FROM access_result r JOIN p USING(cell_id)
JOIN service_audit a USING(entrance_id)
WHERE r.scenario='BASE_D125' AND r.covered=1 AND a.source='synthetic'
GROUP BY a.step_free ORDER BY assigned_covered_population DESC;

-- Q6: Pilot benefit: population newly inside the proxy threshold, by candidate.
WITH p AS (SELECT cell_id,SUM(population) AS n FROM population_group GROUP BY cell_id)
SELECT e.entrance_id,e.candidate_rank,COUNT(*) AS newly_covered_cells,
 SUM(p.n) AS newly_covered_population
FROM access_result b JOIN access_result s USING(cell_id)
JOIN p USING(cell_id) JOIN rail_entrance e ON e.entrance_id=s.entrance_id
WHERE b.scenario='BASE_D125' AND s.scenario='PILOT_D125'
 AND b.covered=0 AND s.covered=1 AND e.pilot_selected=1
GROUP BY e.entrance_id ORDER BY newly_covered_population DESC,e.entrance_id;

-- Q7: Reproducibility and row-count audit (all five domain tables).
SELECT 'grid_cell' AS entity,COUNT(*) AS rows_total,COUNT(*) AS artificial_rows FROM grid_cell
UNION ALL SELECT 'population_group',COUNT(*),COUNT(*) FROM population_group
UNION ALL SELECT 'rail_entrance',COUNT(*),SUM(source='synthetic') FROM rail_entrance
UNION ALL SELECT 'service_audit',COUNT(*),COUNT(*) FROM service_audit
UNION ALL SELECT 'access_result',COUNT(*),SUM(source='derived_synthetic') FROM access_result;
