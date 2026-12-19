"""Produces maps/plots from the tested database. Requires matplotlib."""
from pathlib import Path
import math,sqlite3,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Patch
from matplotlib.lines import Line2D
from project import ROOT,OUT,BOUNDS,R_EARTH
INK='#183546';TEAL='#207b72';GAP='#F4DED3';IMPROVE='#E4BC67';NAVY='#243b52'
s,w,n,e=BOUNDS
con=sqlite3.connect(OUT/'ankara_access.sqlite');con.row_factory=sqlite3.Row
cells=con.execute("""SELECT g.*,b.covered AS base,p.covered AS pilot FROM grid_cell g JOIN access_result b USING(cell_id) JOIN access_result p USING(cell_id) WHERE b.scenario='BASE_D125' AND p.scenario='PILOT_D125'""").fetchall()
stops=con.execute("SELECT * FROM rail_entrance WHERE source='osm' OR pilot_selected=1").fetchall()
fig,axes=plt.subplots(1,2,figsize=(12,5.5),sharey=True)
for ax,is_pilot in zip(axes,(False,True)):
 for c in cells:
  color=TEAL if c['base'] else IMPROVE if c['pilot'] and is_pilot else GAP
  ax.add_patch(Rectangle((c['west'],c['south']),c['east']-c['west'],c['north']-c['south'],facecolor=color,edgecolor='white',lw=.25))
 real=[r for r in stops if r['source']=='osm' and s<=r['latitude']<=n and w<=r['longitude']<=e]
 ax.scatter([r['longitude'] for r in real],[r['latitude'] for r in real],s=7,c=NAVY,alpha=.82,linewidth=0,zorder=4)
 if is_pilot:
  q=[r for r in stops if r['pilot_selected']]
  ax.scatter([r['longitude'] for r in q],[r['latitude'] for r in q],marker='*',s=70,c='#8B3D22',edgecolor='white',lw=.5,zorder=5)
 ax.set_xlim(w,e);ax.set_ylim(s,n)
 ax.set_aspect(1/math.cos(math.radians((s+n)/2)))
 ax.set_xlabel('Longitude (°E)',fontsize=9)
 ax.tick_params(labelsize=8,color='#81909a');ax.set_xticks([32.76,32.82,32.88,32.94])
 ax.set_yticks([39.88,39.91,39.94,39.97])
 ax.spines[['top','right']].set_visible(False)
 ax.set_title('Baseline: mapped entrances' if not is_pilot else 'Pilot: +10 fictional access points',fontsize=12,weight='bold',color=INK)
 ax.annotate('N',xy=(e-.009,n-.006),xytext=(e-.009,n-.018),ha='center',fontsize=9,weight='bold',arrowprops=dict(arrowstyle='-|>',lw=1.3,color=INK),color=INK)
 # Equirectangular scale approximation for map display at the mid-latitude
 length_deg=1000/(R_EARTH*math.pi/180*math.cos(math.radians((s+n)/2)))
 ax.plot([w+.008,w+.008+length_deg],[s+.007,s+.007],c=INK,lw=2.8)
 ax.text(w+.008+length_deg/2,s+.009,'1 km',fontsize=8,ha='center',color=INK)
axes[0].set_ylabel('Latitude (°N)',fontsize=9)
fig.legend(handles=[Patch(facecolor=TEAL,label='Baseline covered'),Patch(facecolor=IMPROVE,label='Newly covered (pilot)'),Patch(facecolor=GAP,label='Outside proxy limit'),Line2D([],[],marker='o',markersize=5,ls='',color=NAVY,label='OSM rail entrance'),Line2D([],[],marker='*',markersize=9,ls='',color='#8B3D22',label='Fictional selected point')],loc='lower center',bbox_to_anchor=(.5,.066),ncol=5,frameon=False,fontsize=8.5)
fig.text(.5,.018,'WGS 84 (EPSG:4326) | 1,000 m threshold, 1.25 detour factor | Study window, not an administrative boundary | © OpenStreetMap contributors (ODbL)',ha='center',fontsize=7.8,color='#485b65')
fig.subplots_adjust(top=.89,bottom=.22,wspace=.11)
fig.savefig(OUT/'access_map.png',dpi=190,bbox_inches='tight',facecolor='white');plt.close(fig)
data=json.loads((OUT/'query_results.json').read_text())['Q1']
fig,ax=plt.subplots(figsize=(8.6,3.2))
labels=['Baseline\nstraight-line','Baseline\n1.25 factor','Baseline\n1.50 factor','Pilot\n1.25 factor']
vals=[r['coverage_pct'] for r in data]
bars=ax.bar(labels,vals,color=['#6f9caa',TEAL,'#6f9caa','#BF8A3A'],width=.62)
ax.bar_label(bars,fmt='%.2f%%',padding=5,fontsize=11,weight='bold',color=INK)
ax.set_ylim(0,53);ax.set_ylabel('Synthetic population covered (%)',fontsize=9)
ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
ax.tick_params(axis='x',labelsize=9)
fig.tight_layout();fig.savefig(OUT/'coverage_chart.png',dpi=180,facecolor='white');plt.close(fig)
