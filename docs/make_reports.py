"""Generate the 10-page submission and detailed Turkish technical walkthrough."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle,Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent/'deliverables';OUT.mkdir(exist_ok=True)
for name,path in [('DV','DejaVuSans.ttf'),('DV-Bold','DejaVuSans-Bold.ttf'),('Mono','DejaVuSansMono.ttf')]:
 pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/dejavu/'+path))
pdfmetrics.registerFontFamily('DV',normal='DV',bold='DV-Bold',italic='DV',boldItalic='DV-Bold')
W,H=A4;M=43;CW=W-2*M
INK=HexColor('#19394a');TEAL=HexColor('#136f63');MUT=HexColor('#52636b');LINE=HexColor('#cfdde1');PALE=HexColor('#eef5f5');ORANGE=HexColor('#ad603d')
def sty(font='DV',size=10.1,leading=14.4,color=INK):
 return ParagraphStyle('x',fontName=font,fontSize=size,leading=leading,textColor=color,spaceAfter=0,allowWidows=0,allowOrphans=0)
S=sty();SM=sty(size=8.6,leading=11.8);B=sty('DV-Bold',size=10,leading=14);CELL=sty(size=8.5,leading=11.5);TH=sty('DV-Bold',size=8.5,leading=11.5,color=white)
class Report:
 def __init__(self,path,lang,total):
  self.c=canvas.Canvas(str(path),pagesize=A4,pageCompression=1)
  self.c.setTitle("Ankara Rail Accessibility GIS" if lang=='EN' else "Ankara Raylı Sistem Erişilebilirliği — Teknik Rapor")
  self.c.setAuthor("Hasret Eray Çınar")
  self.lang=lang;self.page=0;self.total=total
 def begin(self,section,title,kicker=None):
  self.page+=1
  c=self.c;c.setFillColor(TEAL);c.rect(0,H-9,W,9,fill=1,stroke=0)
  c.setFont('DV-Bold',9);c.setFillColor(TEAL);c.drawString(M,H-31,'GMT352  |  '+section.upper())
  c.setFont('DV',8);c.setFillColor(MUT);c.drawRightString(W-M,H-31,'HACETTEPE UNIVERSITY')
  self.y=H-48
  self.p(title,sty('DV-Bold',21,25),gap=9)
  if kicker:self.p(kicker,sty(size=9.5,leading=13,color=MUT),gap=9)
  c.setStrokeColor(LINE);c.line(M,self.y,W-M,self.y);self.y-=15
 def p(self,s,style=S,gap=8):
  p=Paragraph(s,style);_,h=p.wrap(CW,900)
  p.drawOn(self.c,M,self.y-h);self.y-=h+gap
 def sub(self,s):
  self.p(s,sty('DV-Bold',12.1,15.2,TEAL),gap=5)
 def bullet(self,items):
  for t in items:self.p('• '+t,S,5)
 def note(self,s):
  # subtle callout
  p=Paragraph(s,sty(size=9.2,leading=13,color=INK));_,h=p.wrap(CW-18,800)
  self.c.setFillColor(PALE);self.c.roundRect(M,self.y-h-13,CW,h+13,5,fill=1,stroke=0)
  p.drawOn(self.c,M+9,self.y-h-6);self.y-=h+22
 def tbl(self,headers,rows,widths=None,small=False):
  style=sty(size=7.8,leading=10.8) if small else CELL
  data=[[Paragraph(str(x),TH) for x in headers]]+[[Paragraph(str(x),style) for x in row] for row in rows]
  t=Table(data,colWidths=widths or [CW/len(headers)]*len(headers),hAlign='LEFT')
  t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),TEAL),('ROWBACKGROUNDS',(0,1),(-1,-1),[white,PALE]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,0),(-1,0),.6,TEAL),('LINEBELOW',(0,-1),(-1,-1),.5,LINE)]))
  _,h=t.wrap(CW,800);t.drawOn(self.c,M,self.y-h);self.y-=h+11
 def img(self,path,maxh,caption='',maxw=None):
  path=ROOT/path;im=ImageReader(str(path));iw,ih=im.getSize()
  scale=min((maxw or CW)/iw,maxh/ih);ww,hh=iw*scale,ih*scale
  self.c.drawImage(im,(W-ww)/2,self.y-hh,ww,hh,mask='auto');self.y-=hh+6
  if caption:self.p(caption,SM,8)
 def code(self,txt):
  lines=txt.splitlines();font=7.5;lh=10.1;h=len(lines)*lh+16
  self.c.setFillColor(PALE);self.c.roundRect(M,self.y-h,CW,h,4,fill=1,stroke=0)
  self.c.setFillColor(INK);self.c.setFont('Mono',font)
  for i,l in enumerate(lines):
   if pdfmetrics.stringWidth(l,'Mono',font)>CW-16:raise ValueError('Code line too long '+l)
   self.c.drawString(M+8,self.y-11-i*lh,l)
  self.y-=h+10
 def finish(self):
  if self.y<48:raise ValueError(f'Page {self.page} overflow: {self.y}')
  c=self.c;c.setStrokeColor(LINE);c.line(M,39,W-M,39);c.setFont('DV',8);c.setFillColor(MUT)
  c.drawString(M,24,'19 December 2026  |  GMT352 final project' if self.lang=='EN' else '19 Aralık 2026  |  GMT352 teknik çalışma kaydı')
  c.drawRightString(W-M,24,f'{self.page} / {self.total}')
  print(f'{self.lang} page {self.page}: remaining bottom {self.y:.1f}')
  c.showPage()
 def close(self):
  assert self.page==self.total
  self.c.save()

def english():
 r=Report(OUT/'GMT352_Ankara_Rail_Accessibility_Final_Report.pdf','EN',10)
 r.begin('Final Project','GIS-Based Rail Transit Accessibility in Ankara','A spatial decision-support prototype connected to SDG 11.2.1')
 r.p('<b>Hasret Eray Çınar  |  2200674023</b><br/>Hacettepe University, Faculty of Engineering<br/>Department of Geomatics Engineering · Geographical Information Systems (GMT352)<br/>Instructor: Dr. Berk Anbaroğlu',gap=16)
 r.sub('Abstract')
 r.p('This project designs and implements a geospatial decision-support system for screening convenient access to rail public transport in central Ankara. The system integrates 223 mapped railway entrance points derived from OpenStreetMap with 400 synthetic grid cells and 4,800 synthetic demographic cohorts. A relational SQLite database, an entity-relationship model and three UML diagrams support seven tested SQL queries. The nearest eligible access point is calculated using spherical distance; a 1,000 m threshold and illustrative detour multipliers are used to evaluate coverage and sensitivity. A hypothetical pilot adds ten mathematically selected points. Results are demonstration values, not estimates of Ankara’s actual population or official SDG performance.')
 r.tbl(['Real spatial inputs','Artificial / derived rows','Verified tests'],[['223 mapped rail entrances','7,423 across five tables','25 passed']], [CW/3]*3)
 r.sub('Project objective')
 r.p('Develop a reproducible system that can identify locations requiring further transport-access investigation, disaggregate population-weighted coverage by demographic cohort, compare a baseline with fictional interventions, and make assumptions auditable. The project addresses data scarcity and separation of real and synthetic inputs.')
 r.note('<b>Main result:</b> for 55,729 fictional residents, the baseline proxy is 31.44% with a 1.25 detour multiplier; the ten-point hypothetical pilot increases this to 43.69%. No inference about actual citywide rail coverage is made.')
 r.sub('Repository and schedule')
 r.p('<link href="https://github.com/hasretcinar/GMT352-Ankara-Accessibility" color="#136f63">github.com/hasretcinar/GMT352-Ankara-Accessibility</link> (private; instructor access must be granted by the owner). W1 and W2 were completed retrospectively beginning 19 December 2026; no backdated commits are used. W3 deadline: 22 December; final report: 27 December at 23:59.')
 r.finish()
 r.begin('01 · Problem & SDG','Problem definition and literature')
 r.sub('Problem statement')
 r.p('Mapping transit infrastructure alone does not establish convenient access. The same rail corridor can serve some areas better than others when distance, barriers, demand and service constraints differ. This project focuses on rail access because a traceable set of mapped entrances was available for the study. It does not assess the full public transport system.')
 r.sub('SDG 11.2.1')
 r.p('The United Nations indicator under Target 11.2 describes population access to public transport, including disaggregation by sex, age and disability. UN-Habitat’s methodology defines a 500 m walkable distance to lower-capacity modes and 1 km to higher-capacity modes such as rail. The measurement requires an actual walking network and population estimate [1].')
 r.note('<b>Contribution:</b> the database supplies a reusable demand-to-entrance relation and population-weighted indicator structure. Here it computes a rail-only screening proxy from synthetic cohorts. A true network and verified population/service information can later replace the proxy and simulated inputs.')
 r.sub('Scopus-indexed research [2–3]')
 r.p('Ergül, Dalkic-Melek and Tuydes-Yaman (2026) develop a GIS method for detecting supply-demand gaps across bus stops in Konya, Türkiye. Their framework distinguishes service supply (routes, frequency and operating hours) from demand (ridership and nearby activity). Of 4,113 stops evaluated, the authors report 1,014 with high demand and weak supply. The paper is indexed in Scopus; the METU institutional record provides the linked Scopus record 105030348062. The publisher abstract and institutional record were reviewed; full text was not accessed.')
 r.tbl(['Research insight','How this design uses it'],[
 ['Availability alone is insufficient','Separate mapped entrance supply from synthetic demand and service audits.'],
 ['Spatial gaps require prioritisation','Rank underserved cells by simulated demand; visualise gaps in GIS.'],
 ['Alternative provision can be compared','Compare baseline with a simulated, ten-location pilot; report incremental coverage.'],
 ['Service quality matters','Store fictional headway, operating hours, step-free status separately; never identify them as observed.']
 ],[CW*.40,CW*.60])
 r.p('The original scoring model and Konya results are not replicated; this is a simpler distance-based prototype with different data and scope.',SM)
 r.finish()
 r.begin('02 · Scope & requirements','Mini-world, stakeholders and requirements')
 r.p('The study is a rectangular central-Ankara window (39.88–39.99° N, 32.76–32.94° E), divided into 20 × 20 analytical cells. A cell represents a hypothetical demand unit, not a census tract. Each contains mutually exclusive population strata. Entrances represent mapped access points or fictional candidates; audits are simulated; results associate a centroid and scenario with the closest eligible entrance.')
 r.tbl(['Stakeholder / actor','System value'],[
 ['GIS analyst','Import/validate data, run analysis, export mapped results (UC1, UC2, UC7).'],
 ['Transport planner (EGO/ABB role)','Find priority gaps, examine service scenarios and compare pilot (UC4–UC6).'],
 ['Policy analyst / municipality','Interpret cohort-weighted coverage and priority areas (UC3, UC4, UC7).'],
 ['Residents, disability advocates','Indirect beneficiaries; request transparent results and accessibility review.'],
 ['Data steward / academic evaluator','Check reproducibility, limitations, source and licence.']
 ],[CW*.36,CW*.64])
 r.sub('Functional requirements')
 r.tbl(['ID','Requirement / verification'],[
 ['FR1','Import data with source and eligibility; reject invalid inputs.'],
 ['FR2','Generate cells/cohorts, identify nearest eligible access point in four scenarios.'],
 ['FR3','Population-weighted coverage by scenario and demographic strata (Q1–Q2).'],
 ['FR4','Prioritise gaps and assigned entrance demand (Q3–Q4).'],
 ['FR5','Illustrate simulated operational/accessibility audits (Q5).'],
 ['FR6','Compare baseline/pilot and newly covered population (Q6).'],
 ['FR7','Export SQL results, count audits and GIS layers (Q7).']
 ],[50,CW-50])
 r.sub('Nonfunctional requirements')
 r.p('Reproducible seed and pinned source; referential integrity and constraints; offline operation; WGS 84 coordinates with explicit metres; transparent provenance and synthetic flags; no personal data. All output values must be reproducible and appropriately qualified.')
 r.finish()
 r.begin('03 · Data model','Entity–relationship design')
 r.p('Five entities form the conceptual and implemented data model. PK = primary key; FK = foreign key. Each demographic group belongs to one cell. An access result has one cell and one assigned entrance. A rail entrance may have many audits and assignments.')
 r.img('diagrams/er.png',370,'Figure 1. ER diagram: entities, attributes, identifiers and multiplicities. Physical SQL constraints are implemented in sql/schema.sql.')
 r.tbl(['Entity','Key design and cardinality'],[
 ['grid_cell','PK cell_id; unique row/column. One cell supports 12 fixture cohorts and four scenario results.'],
 ['population_group','PK group_id; FK cell_id; unique cell/sex/age/disability.'],
 ['rail_entrance','PK entrance_id; distinct coordinates, source and candidate flag.'],
 ['service_audit','PK audit_id; FK entrance_id; unique entrance/date.'],
 ['access_result','Composite PK (cell_id, scenario); FK entrance_id and cell_id.']
 ],[CW*.32,CW*.68],small=True)
 r.p('The schema uses foreign keys, UNIQUE/CHECK constraints, indexes and scenario-eligibility triggers. It rejects negative counts, duplicated cohort combinations and the use of fictional candidates in baseline results. Test assertions verify fixed fixture cardinalities.',SM)
 r.finish()
 r.begin('04 · UML 1','Use-case diagram')
 r.img('diagrams/use_case.png',470,'Figure 2. Seven functional use cases and three direct actors in the GIS system. Indirect beneficiaries are listed on page 3.')
 r.sub('Use-case example: identify an underserved cell')
 r.p('<b>Actor:</b> transit planner. <b>Precondition:</b> validated entrance and cohort inputs, baseline results available. <b>Flow:</b> select BASE_D125, filter cells outside the 1,000 m proxy, aggregate fictional demand, sort the gaps and inspect the ranked map/table. <b>Postcondition:</b> a transparent candidate list for further review, not a construction decision.')
 r.sub('Actors and implementation trace')
 r.p('The analyst builds and exports (UC1/2/7); the planner uses Q3/Q4/Q5/Q6 (UC4/5/6); the policy analyst uses Q1/Q2/Q3 and maps (UC3/4/7).',SM)
 r.finish()
 r.begin('05 · UML 2 & 3','Interaction and lifecycle')
 r.img('diagrams/sequence.png',250,'Figure 3. Sequence diagram: validated inputs, nearest-distance evaluation, storage, SQL and export.')
 r.img('diagrams/state_machine.png',263,'Figure 4. State machine for an analysis record: input validation, distance calculation, threshold decision and export.')
 r.p('The state diagram specifies conceptual control flow, including invalid-input correction; the CLI aborts validation failures with an error. A new run is required after correcting data.',SM)
 r.finish()
 r.begin('06 · Implementation','Real data, parameters and computational method')
 r.sub('OpenStreetMap input [4–5]')
 r.p('The version-pinned Stations.json of the open repository byigitt/egomac contains mapped OSM railway entrances associated with rail station codes. Only entrance coordinates, mapped labels and grouping codes are extracted; proprietary EGO station-centre coordinates and nearby-stop attributes are excluded. There are 223 unique entrance coordinate pairs associated with 86 station groups; 146 lie inside the study window. The archived commit is dated 14 December 2026, but original OSM observation date is unknown. Data are not a complete service inventory.')
 r.tbl(['Parameter','Value / method'],[
 ['Study window','S 39.88°, W 32.76°, N 39.99°, E 32.94° (WGS 84; EPSG:4326)'],
 ['Grid','20 × 20; 0.0055° latitude, 0.009° longitude; cell centroids (about 612 m × 768 m at mid-latitude)'],
 ['Real eligibility','All 223 OSM entrances, including 77 outside window, retained in baseline search'],
 ['Synthetic demand','Seed 352; 12 mutually exclusive sex/age/disability cohorts per cell; 55,729 artificial persons'],
 ['Candidate selection','200 fictional candidate cell centroids ranked gaps first then demand, distance, ID. Pilot selects 10 uncovered points ≥ 1 km apart.'],
 ['Service audits','423 simulated records; 5–20 min headway, 16–19 h operating, yes/no/unknown step-free; dated 19 Dec 2026'],
 ['Distance / scenarios','Haversine (mean radius 6,371,008.8 m); threshold T = 1,000 m; factors k = 1.00, 1.25, 1.50; pilot k = 1.25']
 ],[CW*.28,CW*.72],small=True)
 r.sub('Algorithm and indicator')
 r.p('For each cell centroid, compute spherical straight-line distances to all eligible entrance points; select the minimum with entrance ID tie-break. The proxy p = k × d; accessible if p ≤ 1,000 m. Baseline scenarios exclude all fictional points, whereas the pilot includes only 10 selected candidates. The synthetic-access share is 100 × Σ(N<sub>i</sub> × covered<sub>i</sub>) / ΣN<sub>i</sub>.')
 r.note('The 1.25 and 1.50 factors are assumed sensitivity parameters, not measured network detours. The actual SDG indicator requires walkable street-network distances and population data. GeoJSON stores longitude first; distances are evaluated in metres (not degrees).')
 r.finish()
 r.begin('07 · Database & queries','Realisation and query results')
 r.tbl(['Table','Total rows','Artificial / derived'],[
 ['grid_cell','400','400'],['population_group','4,800','4,800'],['rail_entrance','423','200'],['service_audit','423','423'],['access_result','1,600','1,600'],['TOTAL','7,646','7,423']
 ],[CW*.45,CW*.25,CW*.30])
 r.p('Each table contains at least 200 artificial or derived fixture rows. All seven queries are executed in SQLite (outputs/queries/Q1.csv–Q7.csv); output provenance distinguishes actual mapped positions and fictional variables.')
 r.tbl(['Query / use case','Example tested result'],[
 ['Q1 (UC3): weighted coverage by scenario','Baseline 1.25: 17,523 / 55,729 = 31.44%.'],
 ['Q2 (UC3): coverage by sex, age, disability','Female 65+, no disability: 1,148 / 3,828 = 29.99%; across strata range 29.99–34.65%.'],
 ['Q3 (UC4): uncovered priority cells','C02-03: 196 fictional residents; 2,741 m proxy distance.'],
 ['Q4 (UC4): nearest-entry assignments','OSM-M25-01: 2,879 assigned, 138 inside threshold; not ridership.'],
 ['Q5 (UC5): simulated step-free/service quality','Covered persons: unknown 6,142; yes 6,045; no 5,336. Audit attributes entirely artificial.'],
 ['Q6 (UC6): pilot newly covered','46 cells; 6,826 simulated persons across 10 selected points.'],
 ['Q7 (UC7): row-count / origin checks','All five tables exceed or equal 200 artificial/derived rows.']
 ],[CW*.43,CW*.57],small=True)
 r.sub('Example of the population-weighted query')
 r.code("""WITH p AS (SELECT cell_id,SUM(population) n
           FROM population_group GROUP BY cell_id)
SELECT scenario, ROUND(100.0*SUM(n*covered)/SUM(n),2) AS pct
FROM access_result JOIN p USING(cell_id)
GROUP BY scenario;""")
 r.p('Complete SQL statements, CSV exports, and the executable database are provided in the repository. Q1–Q7 support the design use cases.',SM)
 r.finish()
 r.begin('08 · Results','Spatial results and scenario sensitivity')
 r.img('outputs/access_map.png',270,'Figure 5. Baseline and hypothetical pilot; the grid is a study window, not an administrative boundary. © OpenStreetMap contributors (ODbL).')
 r.tbl(['Scenario','Covered cells','Fictional people','Proxy share'],[
 ['Baseline straight-line','158','22,276','39.97%'],
 ['Baseline × 1.25','125','17,523','31.44%'],
 ['Baseline × 1.50','104','14,347','25.74%'],
 ['Pilot × 1.25','171','24,349','43.69%']
 ],[CW*.40,CW*.17,CW*.23,CW*.20],small=True)
 r.img('outputs/coverage_chart.png',178,'Figure 6. Population-weighted proxy coverage changes with distance assumptions.')
 r.p('The 1.25 baseline leaves 275 cells outside the proxy. Increasing the multiplier reduces coverage, demonstrating sensitivity to network assumptions. Adding ten fictional points covers 46 additional cells and 6,826 fictional persons (+12.25 percentage points). This is a controlled demonstration, not a recommendation to build rail entrances. The cohort results do not demonstrate actual inequality.',SM)
 r.finish()
 r.begin('09 · Validation & references','Ethics, limitations and reproducibility')
 r.sub('Validation and reproducibility')
 r.p('SQLite integrity/foreign-key checks, validation of 223 coordinates, 400 cells and 4,800 strata, 200 candidate points and ten selected points, threshold flags, nearest distances, monotonic detour sensitivity, pilot non-decrease, candidate spacing, and rejection of invalid population and ineligible scenarios passed (25 tests). Rebuild with <b>python project.py build</b>; rerun with <b>python project.py test</b> or <b>python project.py query</b>.')
 r.sub('Legal, ethical and methodological limits')
 r.p('OSM-derived coordinates carry ODbL attribution and reuse obligations [4–5]. Turkish Law No. 6698 Article 4 requires proportionate, lawful and purpose-limited personal-data processing [6]. No passenger records, addresses, disability or other identifiable personal data are collected. Artificial group attributes must not be used for individual or municipal decisions. Future work should obtain verified bus and rail inventories, actual aggregate population, city boundaries, a routable and accessible pedestrian network, and reliable service/audit data. Consult communities and validate proposed service changes in the field. The source is an incomplete snapshot; thresholds and centroid representation introduce uncertainty. The reported values are not official SDG 11.2.1 values.')
 r.sub('References')
 refs=[
 '[1] United Nations Statistics Division / UN-Habitat (2025). SDG indicator 11.2.1 metadata, updated 23 April 2025. <link href="https://unstats.un.org/sdgs/metadata/files/Metadata-11-02-01.pdf" color="#136f63">UN metadata PDF.</link>',
 '[2] Ergül, H., Dalkic-Melek, G., &amp; Tuydes-Yaman, H. (2026). A GIS-based methodology to assess bus public transit supply-demand gaps. <i>Case Studies on Transport Policy</i>, 24, 101750. <link href="https://doi.org/10.1016/j.cstp.2026.101750" color="#136f63">doi:10.1016/j.cstp.2026.101750.</link>',
 '[3] METU Open Access (2026). Article repository record with Scopus link. <link href="https://open.metu.edu.tr/handle/11511/118933" color="#136f63">hdl.handle.net/11511/118933</link>; <link href="https://www.scopus.com/inward/record.uri?partnerID=HzOxMe3b&amp;scp=105030348062&amp;origin=inward" color="#136f63">Scopus record 105030348062.</link>',
 '[4] OpenStreetMap contributors. <link href="https://www.openstreetmap.org/copyright" color="#136f63">Copyright and ODbL 1.0</link>; <link href="https://osmfoundation.org/wiki/Attribution_Guidelines" color="#136f63">Attribution guidelines.</link>',
 '[5] byigitt/egomac (2026). Archived <link href="https://github.com/byigitt/egomac/blob/aed6e73b1570e228885d6c13a7d1f1f8afe5441b/ios/App/Stations.json" color="#136f63">Stations.json</link> and <link href="https://github.com/byigitt/egomac/blob/aed6e73b1570e228885d6c13a7d1f1f8afe5441b/ios/station-index.sh" color="#136f63">station-index.sh</link>, commit aed6e73b. Accessed 19 Dec 2026.',
 '[6] Personal Data Protection Authority (KVKK). <link href="https://www.kvkk.gov.tr/Icerik/6606/General-Principles-in-Processing-of-Personal-Data" color="#136f63">General Principles in Processing of Personal Data (Article 4).</link>'
 ]
 for ref in refs:r.p(ref,SM,5)
 r.finish();r.close()
def turkish():
 r=Report(OUT/'GMT352_Ankara_Rayli_Sistem_Teknik_Uygulama_Raporu_TR.pdf','TR',12)
 r.begin('Teknik uygulama raporu','Ankara raylı sistem erişilebilirliği','Projenin başlangıcından çalıştırılabilir veritabanına kadar tüm kararlar, veriler ve parametreler')
 r.p('<b>Hasret Eray Çınar · 2200674023</b><br/>Hacettepe Üniversitesi · Geomatik Mühendisliği · GMT352 CBS<br/>Dr. Berk Anbaroğlu',gap=13)
 r.sub('Ne yaptık?')
 r.p('Ankara’nın merkezi kısmında raylı toplu taşımaya erişimi inceleyen bir CBS karar-destek prototipi tasarladık. Gerçek veriler OSM’de işaretlenen raylı sistem girişlerinin koordinatlarıdır. Nüfus, demografik gruplar, denetim bilgileri ve alternatif konumlar ise bilinçli olarak yapay üretildi. Böylece sistemin işleyişini kişisel veri kullanmadan test ettik.')
 r.tbl(['İş paketi','Tamamlanan çıktı'],[
 ['W1 (8 Aralık hedefi)','Problem, SDG, Scopus makalesi, etik/hukuk, mini-world, gereksinimler.'],
 ['W2 (15 Aralık hedefi)','5 varlıklı ER, use-case, sequence, state-machine diyagramları.'],
 ['W3 (22 Aralık hedefi)','SQLite, 7.646 kayıt, 7 sorgu, 25 doğrulama, harita/veri dışa aktarma.'],
 ['Final (27 Aralık 23:59)','10 sayfalık İngilizce rapor (HADİ için); bu ayrı teknik Türkçe rapor.']
 ],[CW*.36,CW*.64])
 r.note('<b>Önemli:</b> Projenin gerçek başlangıcı 19 Aralık 2026’dır. Önceki haftaların işlerini tamamladık fakat eski tarihli commit üretmedik. Hocanın istediği aktif depo için GitHub bağlandı; GitHub Private olduğu için gerekiyorsa hocaya erişim verilmeli.')
 r.sub('Sonuçların özeti')
 r.p('1,25 mesafe katsayısında 55.729 yapay kişiden 17.523’ü kapsama içinde çıktı (%31,44). 10 kurgusal nokta eklendiğinde 24.349 kişi (%43,69). Fark 6.826 yapay kişi ve 12,25 yüzde puandır. Bunlar gerçek Ankara erişim oranı değildir.')
 r.finish()
 r.begin('01 · Konu ve kaynaklar','Problemi seçme ve bilimsel dayanak')
 r.sub('Proje konusu ve sınır kararı')
 r.p('Başlangıçta Ankara’da toplu taşıma erişilebilirliği seçildi. Otobüs duraklarının arşivinde ad ve numaralar vardı fakat koordinatlar yoktu; doğrudan Overpass servisine de erişilemedi. Konumu uydurmak yerine, güvenilir OSM kaynaklı raylı sistem girişleri elde edildi. Bu yüzden kapsam Ankara metro/Ankaray/Başkentray sistemine erişim prototipidir; otobüsleri ve tüm kenti kapsamamaktadır.')
 r.sub('Sürdürülebilir kalkınma hedefi')
 r.p('SDG 11: Sürdürülebilir Şehirler ve Topluluklar. Alt hedef 11.2, herkes için ulaşılabilir toplu taşımaya odaklanır. Gösterge 11.2.1, erişimi kolay olan nüfusun oranını cinsiyet, yaş ve engellilik durumuyla birlikte ele alır. BM/UN-Habitat metoduna göre düşük kapasiteli otobüs gibi türler için 500 m, raylı yüksek kapasiteli sistemler için 1 km <b>yaya yol ağı</b> mesafesi esas alınır. Biz 1 km eşiğini kullanıyoruz ancak yaya yolları yerine Haversine kuş uçuşu mesafesi ve varsayımsal katsayı kullanıyoruz.')
 r.sub('Scopus makalesi')
 r.p('Ergül, H., Dalkic-Melek, G. ve Tuydes-Yaman, H. (2026), <i>A GIS-based methodology to assess bus public transit supply-demand gaps</i>, Case Studies on Transport Policy, 24, 101750. DOI: <link href="https://doi.org/10.1016/j.cstp.2026.101750" color="#136f63">10.1016/j.cstp.2026.101750</link>. ODTÜ kurumsal kaydında <link href="https://open.metu.edu.tr/handle/11511/118933" color="#136f63">Scopus kayıt bağlantısı</link> bulunmaktadır (105030348062). Açık özet ve kurum kaydı incelendi; abonelik gerektiren tam metin okunmuş gibi gösterilmedi.')
 r.p('Makale Konya’da 4.113 otobüs durağını arz-talep boşlukları üzerinden incelemiş; 1.014 durağı yüksek talep ve düşük arz kategorisinde bulmuştur. Bu fikir bizim sistemimizde giriş noktaları (arz), nüfus grupları (talep), ayrı hizmet gözlemi tablosu ve önceliklendirilmiş kapsama boşluklarına dönüştürüldü. Makalenin puanlama metodu aynen uygulanmadı.')
 r.finish()
 r.begin('02 · Veri kaynakları','Gerçek veriyi nasıl elde ettik?')
 r.p('OSM tabanlı arşiv: <link href="https://github.com/byigitt/egomac/blob/aed6e73b1570e228885d6c13a7d1f1f8afe5441b/ios/App/Stations.json" color="#136f63">byigitt/egomac · Stations.json</link>. Sabit commit: aed6e73b1570e228885d6c13a7d1f1f8afe5441b (14 Aralık 2026). Kaynak dosyası için Git blob SHA: 27ca4856c0874594ded538a4c4d44b9bc3219af8. 19 Aralık 2026’da erişildi.')
 r.tbl(['Alan','Açıklama'],[
 ['railway=subway_entrance / train_station_entrance','Kaynak betiği, OSM giriş noktalarını sorgulayıp en yakın raylı istasyon koduyla eşleştirmiş (en çok 350 m).'],
 ['entrance_id','Yerel OSM-kod-sıra biçiminde ID; orijinal OSM node kimliği değildir.'],
 ['station_code','Arşivdeki gruplama kodu; gerçek istasyon adı olarak yorumlanmamalı.'],
 ['label','Varsa OSM etiketi; yoksa NULL/boş.'],
 ['latitude, longitude','OSM kaynaklı gerçek koordinatlar, ondalık derece.'],
 ['source','Gerçek girişler osm; adaylar synthetic.']
 ],[CW*.34,CW*.66])
 r.p('Upstream dosyadaki EGO istasyon merkezi ve komşu otobüs durak bilgilerini almadık. Sadece giriş konumu, etiketi ve gruplama kodunu ayırdık. 223 benzersiz giriş, 86 istasyon grubu. Bunların 146’sı analiz dikdörtgeni içinde, 77’si dışındadır; kenar etkisini azaltmak için tüm 223 nokta aramaya dahildir.')
 r.sub('Reprodüksiyon')
 r.code("""python data/extract_entrances.py Stations.json
python project.py build""")
 r.p('CSV dosyasının SHA-256 değeri:',SM,2)
 r.p('ae04e24000538428ceacd1cefcb32f45e5bfbe9c36192dcf406ebc0e1560bd2a',sty('Mono',7.4,11),6)
 r.note('OSM verilerinin özgün gözlem tarihi kesin olarak bilinmiyor. Arşiv tam/ güncel bir resmi envanter değildir. © OpenStreetMap contributors, ODbL 1.0. data/SOURCES.md dosyasında kaynak ve lisans açıklaması var.')
 r.finish()
 r.begin('03 · Mini-world ve gereksinimler','Sistemi gerçek hayattan soyutlama')
 r.sub('Mini-world')
 r.p('Bir analiz alanı, düzenli grid hücrelerine ayrılır. Hücrelerin merkezi temsili başlangıç noktasıdır. Her hücre yaş, cinsiyet ve engellilik durumuna göre 12 ayrı (birbirini tekrar etmeyen) sentetik grup içerir. Gerçek veya kurgusal raylı sistem girişleri, yapay hizmet denetimleri ve hücre/senaryo başına mesafe sonuçları ayrı tablolarda tutulur.')
 r.tbl(['Aktör / paydaş','Yapabileceği işlem'],[
 ['CBS analisti','Veri yükleme, doğrulama, hesaplama, CSV/GeoJSON dışa aktarma.'],
 ['Ulaşım planlamacısı','Yüksek talep olan boşlukları, hizmet özelliklerini ve pilotu inceleme.'],
 ['Politika/şehir analisti','Nüfus ağırlıklı oran ve demografik kırılım, harita ve rapor.'],
 ['Halk ve engelli hakları temsilcileri','Şeffaflık, erişim engelleri, ileride gerçek saha doğrulaması.']
 ],[CW*.38,CW*.62])
 r.sub('Fonksiyonel gereksinimler')
 r.bullet(['FR1: gerçek ve yapay verileri kaynak etiketiyle yükle, koordinat/anahtarları kontrol et.', 'FR2: 4 senaryoda en yakın uygun erişim noktasını ve eşik durumunu hesapla.', 'FR3: Q1–Q2 ile senaryo ve grup bazında kapsama ölç.', 'FR4: Q3–Q4 ile kapsama boşluğu ve girişe atanmış talebi bul.', 'FR5: Q5 ile yapay hizmet verisini sorgula.', 'FR6: Q6 ile pilotun ek erişim etkisini hesapla.', 'FR7: Q7, CSV, GeoJSON, haritalar, test çıktılarıyla raporla.'])
 r.sub('Fonksiyonel olmayan gereksinimler')
 r.p('Tekrar üretilebilir seed, çevrimdışı çalışma, foreign key ve CHECK kısıtları, standart GeoJSON, WGS84, metre cinsinden hesap, veri lisansı ve mahremiyet, sonuçların doğru nitelendirilmesi.')
 r.finish()
 r.begin('04 · Veritabanı modeli','ER diyagramı ve fiziksel şema')
 r.img('diagrams/er.png',360,'Şekil 1. Beş tablo, PK/FK bağlantıları, alanlar ve çokluklar.')
 r.tbl(['Tablo','Anahtar ve kullanım'],[
 ['grid_cell','cell_id PK; sınır ve merkez. Her satır/sütun çifti eşsiz.'],
 ['population_group','group_id PK; cell_id FK; her gruba ayrı yaş/cinsiyet/engellilik kombinasyonu.'],
 ['rail_entrance','entrance_id PK; gerçek/aday giriş, koordinat, kaynak ve pilot durumu.'],
 ['service_audit','audit_id PK; entrance_id FK; yapay denetim tarihi, headway, hizmet saati, step_free.'],
 ['access_result','(cell_id, scenario) birleşik PK; cell_id ve entrance_id FK. Mesafe, katsayı, eşik ve covered.']
 ],[CW*.32,CW*.68],small=True)
 r.p('Bir hücrenin birden fazla grubu/sonucu, bir girişin birden fazla sonucu/denetimi olabilir. Yapay demografi ve gerçek koordinatlar ayrıdır. SQL trigger’ları, baseline’a aday ve pilot senaryosuna seçilmemiş aday eklenmesini reddeder.',SM)
 r.finish()
 r.begin('05 · Tasarım diyagramları','Use-case diyagramı')
 r.img('diagrams/use_case.png',460,'Şekil 2. Sistem sınırı içindeki yedi kullanım durumu ve üç ana aktör.')
 r.p('<b>Örnek kullanım:</b> ulaşım planlamacısı BASE_D125 senaryosunu seçer. 1.000 m eşik dışında kalan hücreleri filtreler, sentetik nüfuslarını toplar ve büyükten küçüğe sıralar. Haritayı ve Q3 tablosunu inceler; sonuç yalnızca araştırma önceliği verir.')
 r.p('Use-case’lerin SQL ile ilişkisi: UC1/2 veritabanı oluşturma; UC3 Q1/Q2; UC4 Q3/Q4; UC5 Q5; UC6 Q6; UC7 Q7 ve dışa aktarma.',SM)
 r.finish()
 r.begin('06 · Tasarım diyagramları','Sequence ve state-machine')
 r.img('diagrams/sequence.png',250,'Şekil 3. CBS analisti → analiz motoru → SQLite → rapor ve GIS çıktısı. SQL sorguları ve dışa aktarma sırasını gösterir.')
 r.img('diagrams/state_machine.png',265,'Şekil 4. Bir analiz kaydının yaşam döngüsü. Geçersiz giriş düzeltme gerektirir; geçerliyse mesafe ve kapsama sınıfı hesaplanır.')
 r.p('State-machine tasarımı kavramsaldır: mevcut komut satırı uygulaması hatalı veriyle karşılaşırsa durur; veri düzeltildikten sonra yeniden çalıştırılır.',SM)
 r.finish()
 r.begin('07 · Analiz parametreleri','Kullanılan tüm ana parametreler')
 r.tbl(['Parametre','Seçilen değer'],[
 ['CRS / veri sırası','WGS 84, EPSG:4326; GeoJSON koordinat [boylam,enlem]. QGIS metre bazlı gösterim için EPSG:32636 seçilebilir.'],
 ['Sınır','Güney 39,88°; batı 32,76°; kuzey 39,99°; doğu 32,94°. İdari sınır değildir.'],
 ['Grid','20 satır × 20 sütun = 400. Δφ=0,0055°, Δλ=0,009°. Yaklaşık 612 m × 768 m (orta enlem).'],
 ['Rastgele üretim','Seed=352; cinsiyet female/male; yaş 0–17, 18–64, 65+; engellilik yes/no; 12 ayrı grup.'],
 ['Sentetik grup sayıları','Engellilik no: yaş sırasıyla 2–24, 15–65, 1–18. yes: 0–3, 0–8, 0–2. Gerçek demografi değildir.'],
 ['Dünya yarıçapı','R=6.371.008,8 m; Haversine küresel mesafe; eşit mesafelerde küçük ID.'],
 ['Erişim eşiği','T=1.000 m, raylı sistem için SDG eşiği.'],
 ['Dolambaç k','BASE_DIRECT=1; BASE_D125=1,25; BASE_D150=1,5; PILOT_D125=1,25.'],
 ['Aday seçimi','200 hücre merkezi; önce erişimsiz, sonra nüfus ve mesafeye göre azalan sıra, eşitlikte ID.'],
 ['Pilot','İlk 10 uygun erişimsiz aday, aralarında en az 1.000 m. Uygunluk/hat/arsa araştırması yapılmadı.'],
 ['Yapay denetim','423 kayıt; 19.12.2026; headway [5,8,10,12,15,20] dk; çalışma [16,17,18,19] saat; step_free yes/no/unknown.']
 ],[CW*.32,CW*.68],small=True)
 r.sub('Hesap adımları')
 r.p('1. Hücre merkezlerini oluştur. 2. Uygun gerçek girişlere (pilot için +10 aday) Haversine hesapla. 3. Minimum d mesafesini ve giriş kimliğini kaydet. 4. p=k×d. 5. p≤T ise covered=1, değilse 0. 6. Nüfus oranı=100×Σ(N<sub>i</sub>×covered<sub>i</sub>)/ΣN<sub>i</sub>.')
 r.note('Haversine: a=sin²(Δφ/2)+cosφ₁·cosφ₂·sin²(Δλ/2); d=2R·asin(√a). Açı radyan, mesafe metre. Bu bir yaya ağı hesabı değildir; k katsayıları varsayımdır.')
 r.finish()
 r.begin('08 · Veritabanı ve sorgular','Kayıtları üretme, doğrulama ve SQL')
 r.tbl(['Tablo','Toplam','Yapay/türetilmiş'],[
 ['grid_cell','400','400'],['population_group','4.800','4.800'],['rail_entrance','423','200'],['service_audit','423','423'],['access_result','1.600','1.600'],['Toplam','7.646','7.423']
 ],[CW*.45,CW*.25,CW*.30])
 r.p('Ödevin en az 200 yapay kayıt/tabloda şartını karşıladık: sonuç tablosu yapay hücrelerden türetilir, 223 gerçek konum ayrıca saklanır. Python betiği sql/schema.sql dosyasını çalıştırarak SQLite veritabanını kurar, 7 sorguyu yürütür, CSV ve GeoJSON oluşturur.')
 r.code("""python project.py build
python project.py test
python project.py query
python plot_results.py""")
 r.sub('25 doğrulama testi')
 r.p('SQLite integrity_check; foreign_key_check; koordinat sayısı; Haversine sıfır, simetri ve 1° doğrulaması; tüm tablo sayıları; 200 aday/10 seçim; 4 senaryo ve 12 grup/hücre; senaryo kaynak ayrımı, eşik formülü, katsayı monotonluğu, pilot kapsam düşmemesi, 1.600 mesafenin yeniden hesabı, adaylar arası 1 km, negatif nüfus ve geçersiz aday güncellemelerinin reddi. Tümü başarılı.')
 r.note('Ana çıktı: outputs/ankara_access.sqlite. outputs/validation.txt ve outputs/build_log.txt test ve sorgu kanıtıdır. Python standart kütüphanesi ile veri ve SQL çalışır; sadece harita/UML çizimi için matplotlib, DOT diyagramları için Graphviz gerekir.')
 r.finish()
 r.begin('09 · Sorgu sonuçları','7 SQL sorgusu ve hocaya açıklaması')
 r.tbl(['Sorgu','Ne yaptı / örnek sonuç'],[
 ['Q1: kapsama','Senaryoya göre toplam yapay nüfus ve covered=1 olanların nüfusunu böldü. BASE_D125: 17.523/55.729=%31,44.'],
 ['Q2: demografik','Cinsiyet, yaş, engellilik durumuna göre GROUP BY. 65+ kadın, disability=no: 1.148/3.828=%29,99.'],
 ['Q3: boşluk önceliği','BASE_D125 ve covered=0 filtre; nüfusa göre büyükten küçüğe. C02-03: 196 kişi, 2.741 m.'],
 ['Q4: girişe atanma','En yakın gerçek girişin kimliğine göre toplama; OSM-M25-01 2.879 atanmış, 138 erişimli kişi. Yolcu sayısı değil.'],
 ['Q5: denetim','Kapsanan hücrelerin sentetik step_free grupları; unknown 6.142, yes 6.045, no 5.336. Headway hücre ataması üzerinden ortalama simülasyon.'],
 ['Q6: pilot farkı','Baseline covered=0, pilot covered=1. 46 hücre ve 6.826 yeni yapay erişimli kişi, 10 seçilmiş aday.'],
 ['Q7: hacim','UNION ALL ile toplam ve yapay/türetilmiş kayıt sayısı. 5 tabloda şart sağlandı.']
 ],[CW*.25,CW*.75],small=True)
 r.sub('Örnek Q1 kodu')
 r.code("""WITH p AS (SELECT cell_id,SUM(population) n
           FROM population_group GROUP BY cell_id)
SELECT scenario, SUM(n) AS sample_population,
       SUM(n*covered) AS covered_population,
       ROUND(100.0*SUM(n*covered)/SUM(n),2) AS pct
FROM access_result JOIN p USING(cell_id)
GROUP BY scenario;""")
 r.p('Tam ve test edilmiş 7 sorgu sql/queries.sql dosyasındadır. Sonuçlar outputs/queries/Q1.csv ... Q7.csv ve query_results.json içinde yer alır.')
 r.finish()
 r.begin('10 · Harita sonuçları','QGIS ve sonuçları yorumlama')
 r.img('outputs/access_map.png',255,'Şekil 5. Gerçek OSM giriş noktaları, yapay hücreler ve seçilen kurgusal adaylar. © OpenStreetMap contributors (ODbL).')
 r.tbl(['Senaryo','Kapsanan hücre','Yapay kişi','Oran'],[
 ['BASE_DIRECT','158','22.276','%39,97'],
 ['BASE_D125','125','17.523','%31,44'],
 ['BASE_D150','104','14.347','%25,74'],
 ['PILOT_D125','171','24.349','%43,69']
 ],[CW*.40,CW*.20,CW*.20,CW*.20])
 r.img('outputs/coverage_chart.png',155,'Şekil 6. Dolambaç katsayısı arttıkça kapsama azalır; pilot kapsamı test amacıyla arttırır.')
 r.p('QGIS: outputs/grid_access.geojson poligon; rail_entrances.geojson nokta; nearest_links.geojson çizgi. Katmanları aç, baseline_covered ve newly_covered alanlarına göre kategorize et. Noktalarda source=osm veya pilot_selected=1 filtresi kullan. Çizgiler düz mesafe bağlantılarıdır; gerçek yürüyüş güzergâhı değildir.',SM)
 r.finish()
 r.begin('11 · Teslim ve sözlü hazırlık','Dosyalar, etik ve sınırlamalar')
 r.sub('Dosya yapısı ve teslim')
 r.tbl(['Dosya / klasör','Ne işe yarıyor?'],[
 ['README.md, docs/W1–W3...md','Proje başlangıcı, gereksinim, tasarım, uygulama ve test açıklamaları.'],
 ['data/osm_rail_entrances.csv + SOURCES.md','Gerçek veriler ve kaynak/lisans bilgisi.'],
 ['sql/schema.sql + queries.sql','5 tablo, kısıtlar, indeksler ve 7 SQL sorgusu.'],
 ['project.py, plot_results.py','Verilerin üretimi, analiz ve harita çizimi.'],
 ['diagrams/','ER + üç UML; PNG, SVG ve kaynak dosyalar.'],
 ['outputs/','Çalıştırılmış SQLite, CSV/GeoJSON, test/log/harita sonuçları.'],
 ['GitHub','hasretcinar/GMT352-Ankara-Accessibility; özel repo. Gerekirse hocaya erişim ver.'],
 ['İngilizce 10 sayfa PDF','27 Aralık 23:59’a kadar HADİ’ye yüklenecek tek final raporu. Bu Türkçe rapor kişisel çalışma için.']
 ],[CW*.40,CW*.60],small=True)
 r.sub('Hukuk ve etik')
 r.p('OSM kullanımı ODbL 1.0 ve kaynak atfıyla yapılır. KVKK 6698 Madde 4’ün hukuka uygun, amaçla sınırlı ve ölçülü veri işleme ilkeleri dikkate alınır. Gerçek kişilerin konumu, sağlık/engellilik kaydı veya bilet verisi toplanmadı. Yapay hizmet denetimleri gerçek kabul edilemez. Gerçek planlamada yetkili veri, yürünebilir yol ağı, erişilebilirlik ve saha kontrolü zorunludur.')
 r.sub('Hocaya kısa anlatım')
 r.p('“I built a GIS decision-support prototype for rail access in Ankara. I used real OpenStreetMap rail entrances and synthetic population groups. I designed five relational entities and three UML diagrams. I calculated nearest entrance distances, applied the one-kilometre proxy, executed seven SQL queries, and tested twenty-five checks. The results are simulated, not the official SDG indicator.”')
 r.p('Kaynaklar: BM 11.2.1 metadata (2025); Ergül vd. (2026), DOI 10.1016/j.cstp.2026.101750 ve Scopus kayıt 105030348062; OpenStreetMap ve byigitt/egomac sabit arşivi; KVKK Kurumu Madde 4. İngilizce raporun 10. sayfasında tıklanabilir bağlantılar yer alır.',SM)
 r.finish();r.close()
english();turkish()
