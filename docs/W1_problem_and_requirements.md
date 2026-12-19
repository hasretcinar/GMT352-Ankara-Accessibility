# W1 — Problem definition, SDG, literature and ethics

**Course:** GMT352 Geographical Information Systems, Hacettepe University.  
**Project:** A GIS-based rail public transport accessibility and gap-screening prototype for Ankara.  
**Catch-up:** Work actually initiated on 19 December 2026; targets originally scheduled for 8 and 15 December were completed retrospectively.

## Problem and objective
The presence of rail service does not imply equally convenient access. This project turns mapped rail entrance coordinates into a repeatable, spatial decision-support workflow: define a study window, create synthetic aggregate demand, link each cell centroid to its closest eligible rail entrance, classify a distance proxy and identify underserved cells and demographic scenarios. Evaluate an illustrative alternative by adding 10 fictional access points; report results and limitations. It does not propose specific real infrastructure or measure official citywide accessibility.

## SDG linkage
SDG 11 (Sustainable Cities and Communities), target 11.2, indicator 11.2.1 concerns people with convenient access to public transport, disaggregated by sex, age and disability. UN metadata uses street-network walking distances: 500 m for low-capacity modes, 1 km for high-capacity modes such as rail. See [UN metadata April 2025](https://unstats.un.org/sdgs/metadata/files/Metadata-11-02-01.pdf). The present rail-only proxy uses 1 km and the synthetic population share. The geometrical straight-line distance is a lower bound to an actual route; 1.25/1.50 detour multipliers are illustrative sensitivity assumptions and not measured walking routes. Official reporting would require a verified service inventory including buses, routable pedestrian network, population estimates, consistent urban boundary, and accessibility/availability verification.

## Academic paper
Ergül, H., Dalkic-Melek, G., & Tuydes-Yaman, H. (2026). A GIS-based methodology to assess bus public transit supply-demand gaps. *Case Studies on Transport Policy*, 24, 101750. [DOI](https://doi.org/10.1016/j.cstp.2026.101750). [METU repository record](https://open.metu.edu.tr/handle/11511/118933) links to [Scopus record 105030348062](https://www.scopus.com/inward/record.uri?partnerID=HzOxMe3b&scp=105030348062&origin=inward); [METU AVESIS](https://avesis.metu.edu.tr/yayin/987a309d-0e36-468d-a255-e794da70f330/a-gis-based-methodology-to-assess-bus-public-transit-supply-demand-gaps) documents Scopus indexing. The abstract and institutional record, not the paywalled full text, were reviewed.
The authors examined 4,113 bus stops in Konya. They combine indicators of route count, departures, operating period, ridership and nearby activity into supply/demand scores; 1,014 stops exhibited comparatively weak supply and strong demand. The project adapts the distinction between supply and demand: mapped entrances represent spatial availability, synthetic cohorts represent demand, and separate simulated audits illustrate possible service quality assessment. Ranking uncovered high-demand cells and comparing alternatives use the paper's gap-screening concept; the paper's five-factor scoring, survey data and results are NOT reproduced. We chose rail rather than bus because reliable coordinates were available for mapped rail entrances. 
## Legal and ethical issues
- The data acquisition method uses a version-pinned archived OSM extract; ODbL 1.0 attribution and redistribution terms are retained. No proprietary EGO station centre/nearby-stop data are included. See data/SOURCES.md.
- Under Turkish Personal Data Protection Law No. 6698 Article 4, processing must be lawful, purpose-limited, proportionate, accurate and retention-limited ([KVKK Authority](https://www.kvkk.gov.tr/Icerik/6606/General-Principles-in-Processing-of-Personal-Data)). No person-level address, location history, ticket data, identities or disability records are collected. Only artificial aggregate counts exist. A future implementation must establish the proper legal basis, aggregate data, restrict access and set retention/deletion rules. 
- No conclusions about actual demographic disparities or actual step-free access are warranted. Fictional pilot points are mathematical test locations, not site plans, rail alignment or construction proposals. Require field checks, community input, affordability/service/safety and accessibility review before policy use.
- Publish limitations and data vintage; no unsupported claims about coverage or official affiliation. 
## Mini-world
A 20×20 grid within 39.88–39.99 N, 32.76–32.94 E (central Ankara study window, not a district or municipal boundary). A cell is a synthetic demand unit with centroid and bounds. It contains 12 mutually exclusive aggregate cohorts. A rail entrance is a mapped access point or test candidate, not necessarily a distinct station. An audit records fictional service attributes at an entrance. Access result associates each cell/scenario with the closest eligible entrance and an indicator. All 223 OSM points are retained in the nearest search (146 are inside the study window) to allow nearby points outside the rectangle to serve cells.
## Actors and stakeholders
| Actor / stakeholder | Need | Use cases / value |
|---|---|---|
| GIS analyst | Validate, reproduce and export spatial data | UC1, UC2, UC7; clear provenance and QGIS layers |
| Transit planner (EGO/ABB as intended roles only) | Screen service gaps and compare alternatives | UC4–UC6; identify cells for further review |
| Policy analyst / municipality | Assess proxy across demographic groups | UC3, UC4, UC7; evidence for equity discussion |
| Residents and disability advocacy groups | Fair access, transparency | Indirect beneficiaries; review map, assumptions and accessibility concerns |
| Data steward/academic evaluator | Audit data quality and licence | Review schema, source and validation |
## Functional requirements
- FR1 / UC1: ingest unique WGS84 entrance records with data provenance; distinguish synthetic candidates from observations; validate coordinates and key constraints.
- FR2 / UC2: generate 400 cells, 12 cohorts per cell and results for four scenarios using Haversine distance.
- FR3 / UC3: compute population-weighted coverage by scenario and cohort; use SQL Q1/Q2.
- FR4 / UC4: list highest synthetic demand gaps and closest-entry assignments; Q3/Q4.
- FR5 / UC5: demonstrate the service-audit quality join using explicitly simulated attributes; Q5.
- FR6 / UC6: compare baseline with 10 selected fictional candidates; Q6.
- FR7 / UC7: export CSV, GeoJSON maps, row counts and validation; Q7.
## Nonfunctional requirements
NF1 deterministic seed 352, pinned source and reproducible build offline; NF2 SQLite foreign keys, checks, integrity tests, unique coordinates and legal scenario selection; NF3 standard-library analysis independent of commercial tools; NF4 WGS84, lat/lon validated, GeoJSON lon/lat order; NF5 ethical disclosure, ODbL attribution, no real personal data; NF6 reporting must distinguish physical, simulated and derived values and avoid official-measurement claims.
