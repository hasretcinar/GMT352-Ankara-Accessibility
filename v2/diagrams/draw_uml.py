"""Build editable-source UML use case and sequence illustrations."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Ellipse,Circle,FancyArrowPatch
P=Path(__file__).resolve().parent
INK='#1b3446'; BLUE='#315F77'; BG='#EDF5F7'; TEAL='#136F63'
def save(fig,name):
 fig.savefig(P/(name+'.png'),dpi=190,bbox_inches='tight',facecolor='white')
 fig.savefig(P/(name+'.svg'),bbox_inches='tight',facecolor='white')
 plt.close(fig)
def actor(ax,x,y,label):
 ax.add_patch(Circle((x,y+.50),.14,fill=False,color=INK,lw=1.8))
 ax.plot([x,x],[y+.36,y-.05],color=INK,lw=1.8)
 ax.plot([x-.26,x+.26],[y+.15,y+.15],color=INK,lw=1.8)
 ax.plot([x-.22,x,x+.22],[y-.35,y-.05,y-.35],color=INK,lw=1.8)
 ax.text(x,y-.53,label,ha='center',va='top',fontsize=10,color=INK,weight='bold')
def usecase():
 fig,ax=plt.subplots(figsize=(9.6,7.0));ax.set_xlim(0,10);ax.set_ylim(0,7);ax.axis('off')
 ax.add_patch(Rectangle((2.5,.20),5,6.5,fill=False,lw=1.5,edgecolor=BLUE))
 ax.text(5,6.55,'Çankaya transit accessibility system',ha='center',va='top',weight='bold',fontsize=13,color=INK)
 cases=[(5,5.85,'UC1  Import / validate data'),(5,5.02,'UC2  Compute network distances'),
        (5,4.19,'UC3  Inspect coverage by mode'),(5,3.36,'UC4  Rank uncovered population'),
        (5,2.53,'UC5  Audit stop inventory'),(5,1.70,'UC6  Check routing quality'),
        (5,.87,'UC7  Export maps & reports')]
 links=[(1.40,5.3,3.04,5.85),(1.40,5.3,3.04,5.02),(1.40,5.3,3.04,.87),
        (1.40,2.6,3.04,3.36),(1.40,2.6,3.04,2.53),(1.40,2.6,3.04,1.70),
        (8.60,3.7,6.96,4.19),(8.60,3.7,6.96,3.36),(8.60,3.7,6.96,.87)]
 for a,b,c,d in links:ax.plot([a,c],[b,d],c='#7a8895',lw=1.15,zorder=1)
 for x,y,t in cases:
  ax.add_patch(Ellipse((x,y),3.92,.65,facecolor=BG,edgecolor=BLUE,lw=1.4,zorder=5))
  ax.text(x,y,t,ha='center',va='center',fontsize=10.2,color=INK,zorder=6)
 actor(ax,1.1,5.3,'GIS analyst')
 actor(ax,1.1,2.6,'Transit planner')
 actor(ax,8.9,3.7,'Policy analyst')
 save(fig,'use_case')
def sequence():
 fig,ax=plt.subplots(figsize=(10.4,5.6));ax.set_xlim(0,10.5);ax.set_ylim(0,6.3);ax.axis('off')
 xs=[1.3,3.9,6.5,9.1];roles=['GIS analyst','Analysis engine','SQLite database','Report / GIS export']
 for x,r in zip(xs,roles):
  ax.add_patch(Rectangle((x-1.12,5.72),2.24,.45,facecolor=BG,edgecolor=BLUE,lw=1.5))
  ax.text(x,5.945,r,va='center',ha='center',fontsize=10.3,weight='bold',color=INK)
  ax.plot([x,x],[5.72,.35],ls='--',lw=1,c='#9caeb8')
 arrows=[(0,1,5.40,'1. Load boundary, OSM and WorldPop',False),(1,2,4.80,'2. Read graph, stop and population inputs',False),
         (2,1,4.25,'3. Validated nodes, edges and cells',True),(1,1,3.68,'4. Snap + multi-source Dijkstra',False),
         (1,2,2.95,'5. Store 500 m / 1,000 m classes',False),(1,2,2.38,'6. Execute Q1–Q7',False),
         (2,1,1.82,'7. Query results',True),(1,3,1.24,'8. Export GIS layers and CSV',False),
         (3,0,.67,'9. Inspect map / results',True)]
 for a,b,y,label,dashed in arrows:
  if a==b:
   x=xs[a];ax.plot([x,x+1.1,x+1.1],[y,y,y-.32],c=TEAL,lw=1.3)
   ax.add_patch(FancyArrowPatch((x+1.1,y-.32),(x,y-.32),arrowstyle='->',mutation_scale=12,color=TEAL,lw=1.3))
   ax.text(x+.1,y+.09,label,fontsize=9.4,color=INK)
  else:
   ax.add_patch(FancyArrowPatch((xs[a],y),(xs[b],y),arrowstyle='->',mutation_scale=12,color=TEAL,lw=1.3,linestyle='--' if dashed else '-'))
   ax.text((xs[a]+xs[b])/2,y+.10,label,ha='center',fontsize=9.1,color=INK)
 save(fig,'sequence')
usecase();sequence()
