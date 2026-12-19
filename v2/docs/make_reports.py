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
OUT=ROOT.parent/'deliverables_v2';OUT.mkdir(exist_ok=True)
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
  self.c.setTitle("Çankaya 2024 Public Transport Accessibility GIS" if lang=='EN' else "Çankaya 2024 Toplu Taşıma Erişilebilirliği — Teknik Rapor")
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
 r=Report(OUT/'GMT352_Cankaya_2024_Final_Report_V2.pdf','EN',10)
 r.begin('Final project','Walking Accessibility to Public Transport in Çankaya, Ankara','A reproducible 2024 GIS analysis aligned with SDG 11.2.1')
 r.p('<b>Hasret Eray Çınar | 2200674023</b><br/>Hacettepe University · Faculty of Engineering<br/>Department of Geomatics Engineering · GMT352 Geographical Information Systems<br/>Instructor: Dr. Berk Anbaroğlu',gap=14)
 r.sub('Abstract')
 r.p('This project implements a spatial decision-support system for measuring modelled pedestrian access to public transport. The analysis combines a February 2024 OpenStreetMap (OSM) road and transit snapshot, WorldPop 2024 constrained population grids, and the actual TÜİK ADNKS district total. A five-entity relational database stores topological pedestrian edges, stops, raster-cell population and access results. Multi-source Dijkstra calculates network-based distances in metres, including origin and destination snap connectors. Seven SQL queries and an independent artificial fixture demonstrate the design.')
 r.tbl(['Official district population','Estimated within thresholds','Estimated outside thresholds'],[['947,330','649,534 (68.56%)','297,796 (31.44%)']])
 r.note('<b>Interpretation:</b> the population total is official; its spatial distribution and access totals are model estimates. Access means the union of modelled walking distance ≤500 m to bus/tram or ≤1,000 m to rail. This is not an official district SDG statistic or a field survey.')
 r.sub('Deliverables and schedule')
 r.p('Five relational entities, an ER diagram, three UML diagrams, 627,859 production rows, 2,160 explicitly artificial test rows, seven SQL queries, 29 validation checks, GIS layers and source code.')
 r.p('<link href="https://github.com/hasretcinar/GMT352-Ankara-Accessibility" color="#136f63">github.com/hasretcinar/GMT352-Ankara-Accessibility</link> (private; instructor access must be granted by the owner). Version 2 replaces the initial rail-only demonstration. W1 and W2 completed retrospectively on 19 December 2026; W3 due 22 December; final due 27 December at 23:59. No backdated commits.')
 r.finish()
 r.begin('01 · Problem and research','SDG contribution and literature')
 r.sub('Problem definition')
 r.p('Transit availability alone does not establish convenient access: streets, barriers and the distribution of residents influence walking distances. Çankaya is an example of a complex geospatial engineering problem combining raster, vector topology, relational data, shortest-path algorithms and spatial visualisation. The system identifies population-weighted gaps for further investigation.')
 r.sub('SDG 11.2.1 [1]')
 r.p('Target 11.2 promotes safe, affordable, accessible and sustainable transport. UN-Habitat’s methodology uses a walkable distance of 500 m for lower-capacity transport and 1,000 m for higher-capacity modes. We estimate a district-level proxy for the total population using a real mapped pedestrian network. No verified age, sex or disability disaggregation is available, and the district is not the official urban extent.')
 r.sub('Scopus-indexed full-text study [2]')
 r.p('Nieland et al. (2025) introduce PtAC, an open-source tool that estimates SDG 11.2.1 with open population and transport data. Their network-based approach routes from population raster centroids to public transport access locations. Their comparison across 33 cities reports R² = 0.97 and median difference of 2.3 percentage points. This supports the use of open network-based screening; it is not validation of our Çankaya result.')
 r.tbl(['Paper finding / technique','Application in this project'],[
 ['Population raster centroids','WorldPop constrained 2024 positive cells, calibrated to ADNKS.'],
 ['Separate capacity thresholds','500 m bus/tram; 1,000 m rail, union without overlap.'],
 ['Open walking network','Original OSM node/way topology; shortest paths in UTM.'],
 ['Transparent validation','Independent fixture, 29 checks, ten reconstructed paths.']
 ],[CW*.41,CW*.59])
 r.p('Unlike PtAC, the implementation adds the two straight snap connectors and uses WorldPop rather than WSF-Pop. It independently implements graph calculations. The paper includes Ankara, but its geographic extent, sources and dates differ; direct numerical comparison is inappropriate.',SM)
 r.finish()
 r.begin('02 · Scope and requirements','Mini-world, actors and requirements')
 r.p('Mini-world: the OSM Çankaya administrative polygon (relation 1812321), positive 2024 population cells and an adjacent buffered walkable network with mapped transit locations. Each cell is represented by a centroid, two nearest-stop distances, mode flags, and an explicit routing status. Population is a fractional estimate rather than an individual record.')
 r.tbl(['Stakeholder / actor','Role and value'],[
 ['GIS analyst','Import and validate data, generate routes and GIS layers.'],
 ['Transport planner (EGO/ABB role)','Find underserved areas, compare threshold sensitivity and examine stop inventory.'],
 ['Policy analyst / municipality','Interpret population-weighted coverage and the unresolved share.'],
 ['Residents / disability advocates','Indirect beneficiaries; request further field and step-free investigation.'],
 ['Data steward / evaluator','Verify provenance, constraints, reproducibility and licensing.']
 ],[CW*.40,CW*.60])
 r.sub('Functional requirements')
 r.tbl(['ID','Requirement / implementation'],[
 ['FR1','Import valid district boundary, population raster, OSM graph and stop inventory.'],
 ['FR2','Snap origins and stops to permitted edges and compute low/high shortest distances.'],
 ['FR3','Compute population-weighted coverage and disjoint classes (Q1–Q2).'],
 ['FR4','Quantify distance sensitivity and rank underserved cells (Q3–Q4).'],
 ['FR5','Audit inventory and snap status (Q5).'],['FR6','Verify routing and unresolved population (Q6).'],
 ['FR7','Audit records, export results and GIS layers (Q7).']
 ],[50,CW-50],small=True)
 r.sub('Nonfunctional requirements')
 r.p('Reproducible inputs and parameters; source flags; foreign-key integrity; explicit units; no personal data; separate fictional test database; transparent uncertainty; open-format GIS exports and runnable offline analysis.')
 r.finish()
 r.begin('03 · Data model','Entity–relationship design')
 r.img('diagrams/er.png',385,'Figure 1. ER model: five implemented entities, source flags and cardinalities.')
 r.tbl(['Entity','Keys and relationships'],[
 ['network_node','PK node_id; WGS 84 and projected coordinates. Each node may be referenced by many edges.'],
 ['network_edge','PK edge_id; FK from_node and to_node; positive length.'],
 ['transit_stop','PK stop_id; FK snap_edge_id (nullable); mode/capacity, snap offset and connector.'],
 ['population_cell','PK cell_id; unique raster row/column; FK snap_edge_id (nullable); raw and calibrated weight.'],
 ['access_result','PK/FK cell_id; nullable FK low_stop_id/high_stop_id; two distances, flags, routing status.']
 ],[CW*.30,CW*.70],small=True)
 r.p('SQLite CHECK, UNIQUE and FK constraints enforce nonnegative counts, positive edges, mode consistency and distance threshold flags. The separate synthetic fixture shares precisely the same schema.',SM)
 r.finish()
 r.begin('04 · UML 1','Use-case diagram')
 r.img('diagrams/use_case.png',475,'Figure 2. System use cases and direct actors; stakeholder roles on page 3.')
 r.sub('Example: identify an underserved location')
 r.p('<b>Actor:</b> transport planner. <b>Preconditions:</b> validated sources, completed network calculation. <b>Flow:</b> query cells failing both thresholds (Q4), sort by calibrated model population, examine origin and routed lines on the GIS map, check unresolved status. <b>Postcondition:</b> ranked candidates for later field and operations review; no automatic construction recommendation.')
 r.p('Q1–Q7 trace back to FR1–FR7 and are provided in executable SQL. Data owners and indirect stakeholders are not assumed to operate the CLI.',SM)
 r.finish()
 r.begin('05 · UML 2 and 3','Interaction and analysis lifecycle')
 r.img('diagrams/sequence.png',260,'Figure 3. Sequence diagram: source validation, graph construction, routing, database and SQL export.')
 r.img('diagrams/state_machine.png',267,'Figure 4. State machine: validate inputs, snap and route, classify or mark unresolved, export.')
 r.p('Unsnapped or unreachable origins are retained rather than silently discarded. Correction of an invalid input requires a new run.',SM)
 r.finish()
 r.begin('06 · Real data and algorithm','Data integration and parameters')
 r.tbl(['Input','Source / scope'],[
 ['Population','WorldPop 2024 R2025A v1 constrained 100 m Türkiye GeoTIFF [3]; 28,042 positive cells, sum 961,842.27. TÜİK ADNKS 2024 district total 947,330 [4].'],
 ['Boundary','OSM relation 1812321, historic 2024 extent. Raster-cell centre mask: 68,779 pixels.'],
 ['Network and stops','OSM Ankara PBF 16 Feb 2024 [5]; 271,613 nodes and 298,843 edges; 1,319 mapped stops after filtering in buffered extract (1,111 bus; 11 tram; 197 rail).'],
 ['CRS and window','WGS 84 coordinates; UTM 36N EPSG:32636 metres; network W32.5865211 S39.6294957 E33.18353 N39.9667988.'],
 ['Thresholds / snapping','500 m low; 1,000 m high; max 200 m cell connector, 150 m stop connector; 200 m search index bins. Rail fallback centres within 350 m of entrances excluded.']
 ],[CW*.29,CW*.71],small=True)
 r.sub('Processing method')
 r.bullet(['Extract permitted walking ways, preserve original node IDs and consecutive edges; exclude barred/private ways and motorway. Treat eligible edges as bidirectional for pedestrians.','Calibrate each nonzero WorldPop cell by <b>947,330 / 961,842.26895 = 0.9849120075</b>; sum equals ADNKS district total.','Project origins and access locations onto the nearest eligible edge. Dijkstra runs separately from all low- and high-capacity stops, including offsets along edges and straight snap connectors; exact same-edge distances considered.','Compare each distance with its threshold; OR the flags. Count unresolved origins as outside both thresholds, retaining the reason. Export SQLite, GeoTIFF, GeoJSON and SQL results.'])
 r.note('The original WorldPop raster is approximately 92.6 m N–S × 71 m E–W here (nominal 100 m). Centroid and connector assumptions affect fine-scale accessibility estimates.')
 r.finish()
 r.begin('07 · Database and SQL','Database realisation and initial findings')
 r.tbl(['Entity','Production rows','Artificial rows'],[
 ['network_node','271,613','400'],['network_edge','298,843','760'],['transit_stop','1,319','200'],['population_cell','28,042','400'],['access_result','28,042','400'],['Total','627,859','2,160']
 ],[CW*.49,CW*.255,CW*.255],small=True)
 r.p('Every table meets the ≥200 artificial-row requirement without contaminating production. Fixture contains a deterministic 20 × 20 orthogonal street grid (seed 352). Production tables contain actual mapped inputs and derived results; no synthetic records.',SM)
 r.tbl(['Query / use','Empirical output'],[
 ['Q1 · weighted coverage','649,534.35 of 947,330; 68.56%.'],
 ['Q2 · disjoint categories','Both 215,129.23; low only 282,938.92; high only 151,466.20; neither 297,795.65.'],
 ['Q3 · sensitivity','Within 500/1,000/1,500 m: low 498,068 / 774,127 / 873,685; high 127,404 / 366,595 / 529,369.'],
 ['Q4 · priority gaps','P2635-8651: 149.36 estimated persons; low 535.4 m, high 1,821.0 m.'],
 ['Q5 · inventory','1,319 snapped mapped points: 1,111 bus, 11 tram, 197 rail (buffered area).'],
 ['Q6 · reachability','26,155 routed cells; 406 unreachable; 1,481 unsnapped. Unresolved population 8,168.77 (0.86%).'],
 ['Q7 · provenance','627,859 production rows; 2,160 separate artificial fixture rows.']
 ],[CW*.32,CW*.68],small=True)
 r.p('All queries executed on both databases; results and validation logs in outputs/real_queries and outputs/synthetic_queries. Exact fractional weights reported for audit, rounded counts in text.',SM)
 r.finish()
 r.begin('08 · GIS results','Spatial accessibility and example route')
 r.img('outputs/access_map.png',245,'Figure 5. Populated cells classified by the union of the two network thresholds. Urban inset shows finer gaps.')
 r.img('outputs/mode_chart.png',113,'Figure 6. Mutually exclusive population-weighted classes.')
 r.img('outputs/example_route.png',244,'Figure 7. P2635-8651: actual OSM topology and two modelled routes; both are beyond their threshold.')
 r.finish()
 r.begin('09 · Evaluation and references','Validation, legal/ethical aspects and sources')
 r.p('<b>Validation:</b> 15 production and 14 fixture checks passed. Integrity, foreign keys, flags, snapping limits, source separation, exact calibration and minimum distance bound were checked. Known analytic paths (40 and 110 m) tested; ten reconstructed real route lengths matched calculated distance within 0.03 m.')
 r.p('<b>Legal and ethical:</b> use aggregate public data only; no identifiable persons or addresses. KVKK Article 4 supports purpose limitation, accuracy and proportionality [6]. Preserve OSM ODbL attribution [5] and WorldPop licence. Model gaps are not evidence to close or relocate stops; field and service review required.')
 r.p('<b>Limitations:</b> 2024 snapshot, imperfect stop and path tagging, station fallback points, centroid and straight snap connectors, limited buffer, no gradients/steps/crossing quality, frequency, fare, safety or demographic verification. 0.86% of model population unresolved, counted not covered. ADNKS is official total, WorldPop spatial distribution is estimated. No claim of an official SDG indicator or present-day performance.')
 r.sub('References')
 for s in [
 '[1] UN-Habitat. SDG 11.2.1 indicator metadata. <link href="https://unstats.un.org/sdgs/metadata/files/Metadata-11-02-01.pdf">unstats.un.org/sdgs/metadata/files/Metadata-11-02-01.pdf</link>.',
 '[2] Nieland, S., Goletz, M., Krajzewicz, D., &amp; Palacios Lopez, D. (2025). Introducing PtAC – an open source tool to assess SDG 11.2 using open data. Transportation Research Interdisciplinary Perspectives, 32, 101516. <link href="https://doi.org/10.1016/j.trip.2025.101516">doi:10.1016/j.trip.2025.101516</link>. Scopus indexing and open full text: <link href="https://elib.dlr.de/215357/">elib.dlr.de/215357</link>.',
 '[3] WorldPop (R2025A). Türkiye 2024 constrained population, nominal 100 m, v1. <link href="https://hub.worldpop.org/geodata/summary?id=75774">hub.worldpop.org/geodata/summary?id=75774</link>. <link href="https://doi.org/10.5258/SOTON/WP00839">doi:10.5258/SOTON/WP00839</link>.',
 '[4] TÜİK. Address Based Population Registration System (ADNKS), 2024 district total. <link href="https://nip.tuik.gov.tr/Home/Adnks">nip.tuik.gov.tr/Home/Adnks</link>. Original table row and provenance archived.',
 '[5] © OpenStreetMap contributors (2024). Ankara BBBike extract, 16 Feb 2024. <link href="https://github.com/atesahmet0/Ankara-Open-Street-Map/blob/main/ankara.osm.pbf">github.com/atesahmet0/Ankara-Open-Street-Map</link>. <link href="https://www.openstreetmap.org/copyright">ODbL 1.0</link>.',
 '[6] Personal Data Protection Authority (Türkiye). General principles, Article 4. <link href="https://www.kvkk.gov.tr/Icerik/6606/General-Principles-in-Processing-of-Personal-Data">kvkk.gov.tr/Icerik/6606</link>.'
 ]:r.p(s,SM,5)
 r.p('Complete source checksums, methodology, input dates and run instructions are in docs/SOURCES.md and README.md.',SM)
 r.finish();r.close()
def turkish():
 r=Report(OUT/'GMT352_Cankaya_2024_Teknik_Rapor_V2_TR.pdf','TR',12)
 r.begin('Teknik rapor','Çankaya 2024 toplu taşıma yaya erişilebilirliği','Uygulama kaydı · Hasret Eray Çınar · 2200674023')
 r.p('Hacettepe Üniversitesi · Geomatik Mühendisliği<br/>GMT352 CBS · Öğretim üyesi: Dr. Berk Anbaroğlu')
 r.sub('Ne yaptık?')
 r.p('Gerçek 2024 verileriyle Çankaya’da toplu taşımaya erişimi hesaplayan tekrar üretilebilir bir CBS sistemi geliştirdik. İlk sürümdeki yapay nüfus ve kuş uçuşu mesafe prototipi artık nihai sonuç değildir. WorldPop, TÜİK ve OpenStreetMap verileri birleştirilerek yaya yol ağı üzerinde Dijkstra algoritması uygulandı.')
 r.tbl(['Gösterge','Sonuç'],[['TÜİK ADNKS 2024','947.330 kişi'],['Pozitif WorldPop hücresi','28.042'],['Erişen tahmini nüfus','649.534,35 (%68,56)'],['Erişemeyen tahmini nüfus','297.795,65 (%31,44)'],['Gerçek veriye dayalı DB','627.859 satır'],['Ayrı yapay test DB','2.160 satır'],['Doğrulama','15 gerçek + 14 yapay kontrol']])
 r.note('Gerçek nüfus sayısı TÜİK toplamıdır. Nüfusun 100 m griddeki dağılımı ve erişebilen kişi sayısı model tahminidir. Rotalar OSM ağından ölçülür; hücre/durak bağlantıları düz hat tahminidir. Arazi ölçümü, güncel hizmet garantisi veya resmi SDG istatistiği değildir.')
 r.p('W1: 8 Aralık, W2: 15 Aralık (geçmiş teslimler; 19 Aralıkta geriye dönük tamamlandı); W3: 22 Aralık; final: 27 Aralık 23.59. İngilizce final raporu 10 sayfa; bu teknik rapor kişisel savunma/inceleme için ayrı hazırlanmıştır.')
 r.finish()
 r.begin('01 · Problem','Ödev gereklilikleri ve literatür')
 r.tbl(['Hocanın isteği','Karşılık'],[['SDG ilişkisi ve problem','SDG 11.2.1; ağ tabanlı yaya erişimi'],['Scopus makalesi','Nieland vd. (2025), tam metin ve kurumsal kayıt'],['Mini-world, actors, requirements','docs/W1.md ve W2.md'],['En az 5 varlıklı ER','5 tablo, ER ve SQL şeması'],['3 UML','Use case, sequence, state machine'],['Her tabloda ≥200 yapay kayıt','Ayrı 2.160 satırlı fixture'],['Gerçek veri ve ≥5 SQL','OSM, WorldPop, ADNKS; 7 sorgu'],['GitHub / final PDF','Özel depo; 10 sayfa İngilizce final raporu']])
 r.sub('Makale ile tasarım ilişkisi')
 r.p('Nieland, Goletz, Krajzewicz ve Palacios Lopez (2025): Introducing PtAC – an open source tool to assess SDG 11.2 using open data. TRIP 32, 101516; DOI 10.1016/j.trip.2025.101516. DLR kaydı Scopus indeksini doğrular. Açık tam metin üzerinden 2.3, 2.6, 3 ve 5. bölümleri incelendi. 33 kent karşılaştırmasında R²=0,97, medyan fark 2,3 yüzde puandır. Bu sonuç bizim örneklemimizin doğruluğunu göstermez.')
 r.p('Makaleden hücre merkezleri, yaya ağında en kısa mesafe, düşük/yüksek kapasiteli ulaşım eşikleri ve açık veri yaklaşımı alındı. Biz WorldPop kullandık, ADNKS toplamına kalibre ettik, bağlantı mesafelerini ekledik ve algoritmayı bağımsız yazdık. Ankara kent sonucu farklı coğrafya ve kaynaklar nedeniyle doğrudan kıyaslanmadı.')
 r.finish()
 r.begin('02 · Veri','Gerçek kaynaklar ve veri hazırlama')
 r.tbl(['Kaynak','Parametre'],[
 ['WorldPop 2024','R2025A v1 constrained, Türkiye 100 m, tur_pop_2024_CN_100m_R2025A_v1.tif; 22.983 × 7.552 piksel; nodata -99999.'],
 ['TÜİK ADNKS 2024','Çankaya ilçe toplamı 947.330; kaynak tablo satırı arşivde.'],
 ['OSM PBF','BBBike Ankara, 16.02.2024; kullanıcı tarafından gönderilen gerçek PBF, MD5 38b9f5785f84e038a947862a7ac90a16.'],
 ['İlçe sınırı','OSM relation 1812321; W32.626521, S39.659496, E33.143530, N39.936799; hukuken onaylı sınır değildir.'],
 ['Ağ tamponu','W32.5865211, S39.6294957, E33.18353, N39.9667988; eşiklerden geniş tampon.'],
 ['Lisans','OSM ODbL 1.0; WorldPop kaynak atfı; TÜİK açık ilçe toplamı.']
 ],[CW*.28,CW*.72])
 r.sub('Raster dosya kontrolü')
 r.p('SHA256: ac7ad2b14141f934295eb7b6224c53cae21c4404864b072f00661dd4e55197bc. WorldPop veri kaydı 75774, DOI 10.5258/SOTON/WP00839. Orijinal Türkiye dosyasının ilçe maskeli alt kümesi ve kalibre edilmiş raster çıktı olarak verildi. Orijinal dosya yeniden hesaplama için kullanılmalı.')
 r.p('OSM topolojisi gerçek düğüm ve yol ID’leriyle korundu; köprü/tünel gibi geometrik kesişmeler sırf koordinat çakıştığı için bağlanmadı. Yasak/private yollar çıkarıldı; yaya erişimi olan yollar iki yönlü varsayıldı.')
 r.finish()
 r.begin('03 · Nüfus','Raster işleme ve kalibrasyon')
 r.bullet(['WGS 84 EPSG:4326 raster; çözünürlük 0,00083333333°; enlem yönünde ~92,6 m, boylam yönünde ~71 m. Nominal 100 m ürün.','İlçe poligonu ile hücre merkezi maskesi (x=8352, y=2601, genişlik=622, yükseklik=334; orijinal raster indeksleri). 68.779 maskeli piksel, 28.042 pozitif hücre. Sıfır ve nodata çıkarıldı.','Ham WorldPop toplamı 961.842,26895259. Gerçek ADNKS 947.330. Oran 0,9849120074870558. Her pozitif hücrede tahmin × oran.','Hücre ID örneği P2635-8651: orijinal raster satırı 2635, sütunu 8651. Her kayıtta ham değer, kalibre değer ve merkez koordinatı.'])
 r.note('<b>Formül:</b> pᵢ = wᵢ × 947330 / Σwᵢ. Kalibre nüfus toplamı tam olarak 947.330 (kayan nokta toleransı). Toplamı sabitlemek model içindeki mekânsal dağılımın gerçek olduğunu garanti etmez.')
 r.img('outputs/mode_chart.png',170,'Erişim sınıfları, kalibre edilmiş paylar. İki moda erişenler yalnızca bir kez sayılır.')
 r.p('Nüfusu yuvarlama yalnızca sunumda yapılır. SQL, ağırlıkları kesirli tutar. Kişinin konutu, adı, yaşı, cinsiyeti veya engellilik özelliği kullanılmamıştır.')
 r.finish()
 r.begin('04 · Ağ hesabı','Yaya ağında mesafe hesabının parametreleri')
 r.tbl(['Parametre','Değer'],[['Projeksiyon','EPSG:32636 UTM 36N; metre'],['Düğümler/kenarlar','271.613 / 298.843'],['Durak adayları','1.377 ham; 58 fallback merkez çıkarıldı; 1.319 tutuldu'],['Modlar','1.111 otobüs, 11 tramvay, 197 raylı; tampon dahil'],['Ulaşım eşikleri','500 m otobüs/tramvay; 1.000 m raylı'],['Snap mesafesi','Hücre 200 m, durak 150 m maksimum'],['İndeks hücresi / fallback','200 m arama kutusu; 350 m raylı giriş yakınında merkez eleme'],['Algoritma','İki çok kaynaklı Dijkstra; kenar içi projeksiyon ve bağlantı uzunluğu']],[CW*.39,CW*.61])
 r.p('Düğüm koordinatları UTM’ye dönüştürülür. Kenar boyu iki komşu düğüm arasındaki düzlemsel geometrik uzunluktur. Hücre ve durak noktası en yakın uygun kenara projekte edilir. Dijkstra iki yönde kenar üzerindeki ofseti ve bağlantıyı hesaba katar. İki nokta aynı kenardaysa doğrudan kenar içi mesafe ayrıca değerlendirilir. Her modda en küçük toplam maliyet seçilir.')
 r.note('Düşük kapasite ve yüksek kapasite ayrı hesaplanır. d_low ≤500 veya d_high ≤1000 ise erişim 1. İkisi de doğruysa bir kez sayılır. Bağlanamayanlara erişim 0, durum unsnapped/unreachable.')
 r.p('Örnek analitik test: 100 m uzunluğundaki bir kenarda 40 ve 80 m ofsetli noktalar arası 40 m; ikinci kenarın 50 m noktasına 110 m. İki sonuç da testte doğrulandı.')
 r.finish()
 r.begin('05 · ER','Veritabanı tasarımı')
 r.img('diagrams/er.png',390,'ER diyagramı — beş varlık, PK/FK ve ilişkiler.')
 r.tbl(['Tablo','Gerçek','Yapay'],[['network_node','271.613','400'],['network_edge','298.843','760'],['transit_stop','1.319','200'],['population_cell','28.042','400'],['access_result','28.042','400'],['Toplam','627.859','2.160']],[CW*.5,CW*.25,CW*.25])
 r.p('PK benzersizlik ve FK ilişkileri, CHECK eşik/mesafe kuralları; gerçek ve yapay kaynak değerleri ayrı. Test veritabanı aynı şemayı kullanır.',SM)
 r.finish()
 r.begin('06 · UML','Use-case diyagramı ve aktörler')
 r.img('diagrams/use_case.png',470,'Kullanım senaryoları — CBS analisti, ulaşım planlamacısı, politika analisti.')
 r.p('CBS analisti veriyi yükler, doğrular, rotaları hesaplar ve dışa aktarır. Ulaşım planlamacısı kapsanmayan hücreleri, eşik duyarlılığını ve durak envanterini inceler. Belediye/politika analisti toplam kapsama ve belirsizliği değerlendirir. Halk/engelli temsilcileri dolaylı yararlanıcıdır.')
 r.finish()
 r.begin('07 · UML','Sequence ve state-machine diyagramları')
 r.img('diagrams/sequence.png',260,'Sequence: veri doğrulama → ağ → hesaplama → veritabanı → sorgu ve dışa aktarım.')
 r.img('diagrams/state_machine.png',265,'State machine: girdi, snap, rota, sınıflandırma, sonuç.')
 r.p('Hatalı girdi düzeltilip sistem yeniden çalıştırılır. Rota bulunamayan hücreler silinmez; ayrı statüyle saklanır.',SM)
 r.finish()
 r.begin('08 · SQL','Yedi gerçek SQL sorgusu')
 r.tbl(['Sorgu','Çıktı / anlamı'],[['Q1','649.534,35 / 947.330 = %68,56; model erişim oranı.'],['Q2','İkisi 215.129,23; yalnız düşük 282.938,92; yalnız yüksek 151.466,20; hiçbiri 297.795,65.'],['Q3','500/1000/1500 m düşük: 498.068/774.127/873.685; yüksek: 127.404/366.595/529.369.'],['Q4','En yoğun kapsanmayan P2635-8651; 149,36 tahmini kişi; 535,4 m otobüs, 1.821,0 m raylı.'],['Q5','1.319 durak/giriş snap edildi; 1.111 otobüs, 11 tramvay, 197 raylı.'],['Q6','26.155 routed; 406 unreachable; 1.481 unsnapped; 8.168,77 tahmini kişi belirsiz (%0,86).'],['Q7','Beş tablo satır sayısı ve artificial kaynağı.']],[75,CW-75])
 r.sub('Örnek SQL (Q1)')
 r.code('SELECT ROUND(100*SUM(p.calibrated_population*a.any_covered)\n /SUM(p.calibrated_population),2) AS covered_pct\nFROM population_cell p JOIN access_result a USING(cell_id);')
 r.p('Sorgular sql/queries.sql; gerçek CSV çıktıları outputs/real_queries; yapay test çıktıları outputs/synthetic_queries. Gerçek SQL sonuçları yeniden hesaplanan model tahminleridir.')
 r.finish()
 r.begin('09 · Haritalar','Gerçek analiz görselleri')
 r.img('outputs/access_map.png',307,'Çankaya ilçe haritası ve merkez yakınlaştırması. Sadece pozitif nüfus hücreleri çizildi.')
 r.img('outputs/example_route.png',273,'Örnek 149,36 tahmini nüfuslu hücre: iki rota, 535 m ve 1.821 m; ikisi de eşik dışında.')
 r.p('Güzergâh uzunluğu OSM yol grafiği ve bağlantılarından hesaplanmıştır; saha yürüyüşü değildir. 10 örnek rota geometrisi mesafeyle 0,03 m toleransta doğrulandı.',SM)
 r.finish()
 r.begin('10 · Kontrol','Doğrulama ve yeniden üretim')
 r.bullet(['Gerçek DB 15 kontrol: bütünlük, FK, hücre başına tek sonuç, pozitif kenarlar, nüfus, eşik, NULL, kapasite, ofset, snap limitleri, toplam kalibrasyon, yapay kayıt olmaması, düz hat alt sınırı ve 10 rota geometrisi.','Yapay DB 14 kontrol: aynı şema, her tabloda en az 200 kayıt, bilinen 40/110 m analitik rota. 20×20 ağ, 120 m kenar, seed=352.','QGIS’te boundary GeoJSON, calibrated_population GeoTIFF, network_access_class GeoTIFF, transport_stops ve sample_walk_routes GeoJSON eklenebilir. Sınıflar 0 hiçbiri, 1 düşük, 2 yüksek, 3 ikisi; 255 nodata.'])
 r.sub('Tekrar çalıştırma')
 r.code('python3 network_analysis.py fixture\npython3 network_analysis.py real --raster /path/worldpop.tif\npython3 export_gis.py /path/worldpop.tif\npython3 plot_results.py')
 r.p('GDAL/OGR, numpy, pyproj ve matplotlib gerekir. data/ osm_network_extract.json, gerçek PBF ve sınır dosyası paket içerisinde; orijinal Türkiye WorldPop rasteri ayrı yüklenen dosyadır. Gerekirse README.md üzerinden kaynaktan edinilir ve SHA256 ile doğrulanır. Scriptte orijinal raster satır/sütun numarası korunur.')
 r.note('Modelde çözülmeyen %0,86 nüfus kapsanmayan sınıfa eklenmiştir. Gerçek saha engelleri, hat sıklığı ve erişilebilirlik özellikleri ayrıca incelenmelidir.')
 r.finish()
 r.begin('11 · Etik ve kaynaklar','Sınırlamalar, kaynakça ve teslim')
 r.p('Kişisel veri yok. KVKK madde 4 amaçla sınırlı, ölçülü ve doğru veri işleme ilkeleri; OSM ODbL atfı; WorldPop kaynak gösterimi. Model, cinsiyet/yaş/engellilik kırılımı, eğim, basamak, kaldırım/karşıdan karşıya geçiş, sıklık, ücret veya güvenlik doğrulamaz. 2024 tarihli tarihsel analizdir. İlçe sınırı ve şehir ölçeği farkı nedeniyle resmi SDG 11.2.1 değeri değildir.')
 r.sub('Kaynaklar')
 for s in ['UN-Habitat, SDG 11.2.1: https://unstats.un.org/sdgs/metadata/files/Metadata-11-02-01.pdf','Nieland vd. (2025), DOI: 10.1016/j.trip.2025.101516. Tam metin ve Scopus kaydı: https://elib.dlr.de/215357/','WorldPop 2024: https://hub.worldpop.org/geodata/summary?id=75774 · DOI: 10.5258/SOTON/WP00839','TÜİK ADNKS: https://nip.tuik.gov.tr/Home/Adnks · https://veriportali.tuik.gov.tr/tr/bulk-download','© OpenStreetMap contributors (2024): https://github.com/atesahmet0/Ankara-Open-Street-Map · https://www.openstreetmap.org/copyright','KVKK Madde 4: https://www.kvkk.gov.tr/Icerik/6606/General-Principles-in-Processing-of-Personal-Data']:r.p(s,SM,6)
 r.sub('Teslim kontrolü')
 r.p('İngilizce 10 sayfalık final PDF + GitHub özel repo bağlantısı. Hoca depoyu göremiyorsa erişim izni sahibi tarafından verilmeli. HADİ yüklemesi öğrenciye aittir. Teknik rapor, kaynak kodu, gerçek SQLite, ayrı test SQLite, GIS katmanları ve sorgu çıktıları ZIP içerisinde kullanılabilir. Eski V1 dosyaları final olarak kullanılmamalıdır.')
 r.finish();r.close()
if __name__=='__main__':
 english();turkish()
