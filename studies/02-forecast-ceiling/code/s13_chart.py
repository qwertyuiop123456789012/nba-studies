"""The information ladder, one picture."""
from common import *; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=pd.read_csv('ladder.csv').set_index('step').ll; F=pd.read_csv('floor.csv').iloc[:3].anchored_ll
BG,INK,MUT,GRID='#ffffff','#191919','#666666','#e4e4e4'; BLUE,ORG='#257de0','#f47230'
rows=[('Home court only',R.home,'f'),('Elo',R.elo,'f'),('Ratings, rest, travel',R.ratings,'f'),('Ratings with luck removed',R.luck,'f'),("Previous game's lineup",R.prev,'f'),("Tonight's true lineup (live model, tested)",R.true,'f'),('Vegas closing line',R.vegas,'f'),('Live model + ratings that saw later games',.5745,'u'),('Perfect knowledge of strength and lineups',F.iloc[0],'u')]
fig,ax=plt.subplots(figsize=(10,6.2),dpi=200); fig.patch.set_facecolor(BG); ax.set_facecolor(BG); prev=None
for i,(n,x,k) in enumerate(rows):
    y=-i-(.5 if k=='u' else 0); c=BLUE if k=='f' else ORG
    if prev and k=='f': ax.plot([prev[0],x],[y,y],color=BLUE,lw=2,alpha=.35,solid_capstyle='round'); ax.plot([prev[0]]*2,[prev[1],y],color=GRID,lw=1)
    if i==8: ax.plot([F.min(),F.max()],[y,y],color=ORG,lw=2,solid_capstyle='round')
    ax.plot(x,y,'o',ms=10,color=c if k=='f' else BG,mec=c,mew=2,zorder=3)
    lab=f'{x:.3f}'; 
    if prev and k=='f': lab+=f'   ({x-prev[0]:+.3f})'
    if i==8: lab=f'about {x:.2f}   (range {F.min():.3f} to {F.max():.3f})'
    left=max(x,prev[0]) if prev and k=='f' else (F.max() if i==8 else x); ax.text(left+.004,y,lab,va='center',ha='left',color=INK,fontsize=10.5) if i>1 else ax.text(x-.004,y,lab,va='center',ha='right',color=INK,fontsize=10.5)
    prev=(x,y)
ax.set_yticks([-i-(.5 if r[2]=='u' else 0) for i,r in enumerate(rows)],[r[0] for r in rows],fontsize=10.5,color=INK); ax.set_xlim(.548,.70); ax.set_ylim(-9.1,.6); ax.set_xticks([.56,.58,.6,.62,.64,.66,.68]); ax.tick_params(length=0,axis='both'); ax.tick_params(axis='x',labelcolor=MUT)
ax.grid(axis='x',color=GRID,lw=.8); ax.set_axisbelow(True); [s.set_visible(False) for s in ax.spines.values()]; ax.axhline(-6.98,color=MUT,lw=.8,ls=(0,(3,3)))
ax.text(.698,-7.2,'Upper limits: not possible as forecasts',ha='right',va='center',color=MUT,fontsize=9.5); ax.set_xlabel('Log loss (lower is better; a coin flip scores 0.693)',color=MUT,fontsize=10)
fig.text(.02,.955,'After ratings, the big gain is knowing who plays',fontsize=15,fontweight='bold',color=INK); fig.text(.02,.915,'Same 3,660 NBA games, 2023-24 to 2025-26. In brackets: change from the step above.',fontsize=10.5,color=MUT)
fig.text(.02,.015,"The true-lineup step was told who was available. Orange points use later games or an estimate of pure luck.",fontsize=9,color=MUT); fig.subplots_adjust(left=.33,right=.98,top=.89,bottom=.12); fig.savefig('information_ladder.png',facecolor=BG)
