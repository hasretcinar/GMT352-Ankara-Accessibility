from pathlib import Path
import json,sqlite3,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
P=Path(__file__).resolve().parent
C=sqlite3.connect(P/'outputs/cankaya_access_2024.sqlite')
O=P/'outputs'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
colors=['#d16b3f','#277aa0','#8c64a2','#16856e']
labels=['Neither','Bus/tram only','Rail only','Both']
rows=np.array(C.execute('SELECT longitude,latitude,low_covered+2*high_covered FROM population_cell JOIN access_result USING(cell_id)').fetchall())
boundary=json.load(open(P/'data/cankaya_boundary_2024.geojson'))['features'][0]['geometry']['coordinates']
def outline(ax):
 for poly in boundary:
  for ring in poly:
   ar=np.array(ring);ax.plot(ar[:,0],ar[:,1],color='#273b46',lw=.85,zorder=4)
def base(ax):
 ax.set_aspect(1/math.cos(math.radians(39.8)));ax.set_facecolor('#f5f6f6');ax.set_xlabel('Longitude (°E)');ax.set_ylabel('Latitude (°N)');ax.tick_params(labelsize=8)
def scale(ax,km):
 x1,x2=ax.get_xlim();y1,y2=ax.get_ylim();x=x1+.04*(x2-x1);y=y1+.05*(y2-y1);d=km/(111.32*math.cos(math.radians((y1+y2)/2)))
 ax.plot([x,x+d],[y,y],color='#172f3a',lw=2.5,zorder=10);ax.text(x+d/2,y+.015*(y2-y1),f'{km} km',ha='center',fontsize=8);ax.annotate('N',xy=(.96,.94),xytext=(.96,.80),xycoords='axes fraction',ha='center',arrowprops={'arrowstyle':'-|>','color':'#172f3a'},fontsize=9)
def pop(ax,size):
 for i in range(4):
  d=rows[rows[:,2]==i];ax.scatter(d[:,0],d[:,1],color=colors[i],s=size,marker='s',linewidth=0,alpha=.88,zorder=3)
 outline(ax);base(ax)
fig,axes=plt.subplots(1,2,figsize=(10.5,5.8),gridspec_kw={'width_ratios':[1.12,1]})
for ax,sz in zip(axes,[.8,3.6]):pop(ax,sz)
axes[0].set(xlim=(32.61,33.155),ylim=(39.645,39.95),title='Çankaya district');scale(axes[0],5)
axes[1].set(xlim=(32.72,32.95),ylim=(39.82,39.945),title='Urban detail');scale(axes[1],2)
fig.suptitle('Estimated 2024 walking access to public transport',fontsize=16,fontweight='bold',x=.5,y=.978)
fig.legend(handles=[Patch(color=c,label=l) for c,l in zip(colors,labels)],ncol=4,loc='lower center',bbox_to_anchor=(.5,.085),frameon=False)
fig.text(.5,.025,'Sources: WorldPop 2024, TÜİK ADNKS 2024, © OpenStreetMap contributors (Feb 2024). Populated cells only.',ha='center',fontsize=8)
fig.subplots_adjust(left=.075,right=.98,bottom=.19,top=.88,wspace=.27)
fig.savefig(O/'access_map.png',dpi=200);plt.close(fig)
cats=[297795.65,282938.92,151466.20,215129.23]
fig,ax=plt.subplots(figsize=(8.6,2.35));left=0
for val,co,lab in zip(cats,colors,labels):
 pct=100*val/947330;ax.barh([0],[pct],left=left,color=co,height=.57)
 ax.text(left+pct/2,0,f'{lab}\n{pct:.1f}%',ha='center',va='center',fontsize=9.5,color='white',fontweight='bold');left+=pct
ax.set(xlim=(0,100),yticks=[],xlabel='Share of calibrated population (%)');ax.set_title('68.56% estimated access · 31.44% outside both thresholds',fontweight='bold',fontsize=13)
for s in ax.spines.values():s.set_visible(False)
fig.tight_layout();fig.savefig(O/'mode_chart.png',dpi=200);plt.close(fig)
routes=[f for f in json.load(open(O/'sample_walk_routes.geojson'))['features'] if f['properties']['cell_id']=='P2635-8651' and f['properties']['geometry_type']=='network_plus_connectors']
coords=np.concatenate([np.array(f['geometry']['coordinates']) for f in routes]);x0,y0=coords.min(0)-.002;x1,y1=coords.max(0)+.002
seg=C.execute('''SELECT n.longitude,n.latitude,m.longitude,m.latitude FROM network_edge e JOIN network_node n ON e.from_node=n.node_id JOIN network_node m ON e.to_node=m.node_id WHERE n.longitude BETWEEN ? AND ? AND n.latitude BETWEEN ? AND ?''',(x0,x1,y0,y1)).fetchall()
fig,ax=plt.subplots(figsize=(8,4.8));ax.add_collection(LineCollection(np.array(seg).reshape(-1,2,2),colors='#b9c5c8',linewidths=.7,zorder=1))
for f in sorted(routes,key=lambda f:f['properties']['capacity']=='low'):
 a=np.array(f['geometry']['coordinates']);p=f['properties'];low=p['capacity']=='low';co='#277aa0' if low else '#8c64a2'
 ax.plot(a[:,0],a[:,1],color='white',lw=5,zorder=2);ax.plot(a[:,0],a[:,1],color=co,lw=2.8,zorder=3,label=('Bus' if low else 'Rail')+f" · {p['distance_m']:,.0f} m (limit {p['threshold_m']:,} m)")
 ax.scatter(*a[-1],s=70,color=co,edgecolor='white',zorder=5)
ax.scatter(*coords[0],s=85,marker='*',color='#d16b3f',edgecolor='white',zorder=6,label='Population cell origin')
base(ax);ax.set(xlim=(x0,x1),ylim=(y0,y1));scale(ax,.5);ax.legend(loc='best',frameon=True,fontsize=9)
fig.suptitle('One underserved cell: shortest mapped routes',fontsize=15,fontweight='bold')
fig.text(.5,.025,'P2635-8651 · 149.36 estimated residents · paths include snap connectors. © OpenStreetMap contributors.',ha='center',fontsize=8)
fig.tight_layout(rect=(0,.035,1,.93));fig.savefig(O/'example_route.png',dpi=200);plt.close(fig)
