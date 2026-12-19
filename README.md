# Ankara rail accessibility GIS | GMT352
Hacettepe University — Geographical Information Systems final project

A reproducible SQLite/GIS decision-support prototype linked to SDG 11.2.1. Real OSM mapped rail entrances (223 unique points) are joined to synthetic grid-cell population and audit data. **The output is a rail-only, straight-line/detour proxy, not Ankara's official SDG access estimate or a real infrastructure recommendation.**

## Quick start
1. Install Python 3.10+ (standard library only for the database).
2. In the project root: `python project.py build`
3. Re-run tests: `python project.py test`
4. Re-run SQL queries: `python project.py query`
5. Optional: install matplotlib; run `python plot_results.py`, `python diagrams/draw_uml.py`. Graphviz DOT produces the ER/state diagrams.
6. Open the outputs/ GeoJSON layers in QGIS (see W3 notes). Query the SQLite DB using DB Browser for SQLite, Python, or the SQLite CLI.

## Deliverables
- [W1 — problem definition, SDG, Scopus paper, mini-world, stakeholders, requirements, ethics](docs/W1_problem_and_requirements.md)
- [W2 — ER diagram and three UML diagrams](docs/W2_system_design.md)
- [W3 — database realisation, seven SQL queries and tests](docs/W3_implementation.md)
- `data/osm_rail_entrances.csv` and [provenance](data/SOURCES.md)
- `sql/schema.sql`, `sql/queries.sql`, `project.py`
- `outputs/ankara_access.sqlite` (built database), CSV/GeoJSON, query results and checks
- `diagrams/` diagram sources and illustrations
- `docs/` final English report and Turkish walkthrough

## Important limits
SDG's actual rail threshold is 1 km *along a pedestrian street network*. The system uses Haversine distance and assumed detour factors (1/1.25/1.5), not network routing. Its rectangular study window is not an official urban boundary, and bus stops are not included. The artificial cohorts, audits and candidate positions are not real counts, service assessments or buildable rail designs. See limitations in the report.

## Schedule and integrity
Work began on 19 December 2026. W1 (8 Dec) and W2 (15 Dec) are catch-up deliverables; actual commit dates are maintained. W3 due 22 Dec; final report due 27 Dec 23:59 on HADİ.
© OpenStreetMap contributors — https://www.openstreetmap.org/copyright. OSM-derived data, derived database and GIS outputs are supplied under ODbL 1.0. See data/SOURCES.md.

### Reports
- [English final report (10 pages)](docs/GMT352_Ankara_Rail_Accessibility_Final_Report.pdf)
- [Turkish technical walkthrough (12 pages)](docs/GMT352_Ankara_Rayli_Sistem_Teknik_Uygulama_Raporu_TR.pdf)

All numerical results in both reports have been verified against the generated SQL outputs.
