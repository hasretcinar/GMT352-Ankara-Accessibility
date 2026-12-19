# W2 — Relational and UML design
See `diagrams/er.svg`, `use_case.svg`, `state_machine.svg`, `sequence.svg` and corresponding PNG/source files.
- ER model: five domain entities. Every group belongs to exactly one grid cell; every result belongs to one cell and one rail entrance. Every audit belongs to one entrance. A cell may have many result rows but exactly four are generated here (one per scenario); the result composite primary key prohibits duplicates. An entrance can be nearest to many cells and have many audit dates. A cell has 12 cohorts in the fixture; the uniqueness constraint prevents duplicated demographic strata. Code validates fixed fixture cardinalities; keys/checks constrain the general model.
- UML use case: the system boundary encloses seven functional use cases. Actors are GIS analyst, transit planner and policy analyst.
- UML sequence: an analyst triggers build/analysis; engine reads validated cells and entrance records from SQLite, computes the deterministic nearest approach and scenario distance, persists results, runs seven SQL queries and exports outputs. The sequence is the conceptual build pipeline, with input generation before the read step.
- UML state machine: an analysis instance begins with loaded inputs, transitions to rejected if invalid (correct and reload) or validated if valid; computes distances, becomes covered or gap under a guard, then exports and terminates. It specifies intended control flow; this CLI aborts invalid builds rather than offering a web-based interactive correction screen.
## Data dictionary
| Table | Primary key | Foreign keys | Meaning |
|---|---|---|---|
| grid_cell | cell_id | — | grid bounds and artificial centroid in decimal degrees, row/col |
| population_group | group_id | cell_id | one of twelve sex/age/disability strata; artificial headcount |
| rail_entrance | entrance_id | — | real mapped OSM point or artificial candidate, source flag, pilot selection and ranking |
| service_audit | audit_id | entrance_id | simulated observation date, headway minutes, opening hours, step-free category |
| access_result | cell_id, scenario | cell_id, entrance_id | nearest-entry key, physical spherical distance in metres, assumed detour, proxy threshold and computed class |
Physical SQL constraints and indices: see sql/schema.sql. Candidate rank is unique and real rows have no rank/selection. Baseline and pilot insert triggers reject ineligible entrances. No real operational attributes are stored.
