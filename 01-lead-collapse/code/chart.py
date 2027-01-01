import matplotlib; import matplotlib.pyplot as plt
from survival import *
G=pd.read_parquet('out/games.parquet');G['spread']=G.spread.astype(float)
M=G[G.ok&(G.season_type==2)&G.season.between(2013,2026)&G.spread.notna()]
a=fit(M.final.to_numpy(float),M[['half','spread']].to_numpy(float),codes(M))
q=M[M.half!=0];s=np.sign(q.half);L=(q.half*s);adj=(q.final-a[1]*q.spread)*s      # take out what the spread expected
b=((L-1)//3*3+2);t=pd.DataFrame({'b':b,'y':adj}).groupby('b').y.agg(['mean','sem','size']);t=t[t['size']>=60]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12})
f,x=plt.subplots(figsize=(7.2,6.4),dpi=170);f.patch.set_facecolor('#fcfcfb');x.set_facecolor('#fcfcfb')
z=np.array([0,32]);x.plot(z,z,color='#898781',lw=2,ls=(0,(4,3)));x.plot(z,.75*z,color='#898781',lw=2)
x.errorbar(t.index,t['mean'],yerr=1.96*t['sem'],fmt='o',ms=8,color='#2a78d6',mec='#fcfcfb',mew=1.5,elinewidth=2,zorder=3)
x.text(21.6,24.2,'Lead holds',ha='right',color='#52514e');x.text(25.2,16.6,'Mazzulla: 20 is really 15',ha='left',va='top',color='#52514e',fontsize=11)
x.set_xlim(0,36);x.set_ylim(0,32);x.set_xlabel('Halftime lead (points)');x.set_ylabel('Average final margin, evenly matched teams')
x.grid(color='#e1e0d9',lw=.8);x.set_axisbelow(True)
for k in x.spines.values(): k.set_visible(False)
x.tick_params(length=0,colors='#52514e')
f.suptitle('Halftime leads shrink by about a quarter',x=.015,ha='left',fontsize=16,fontweight='bold',color='#0b0b0b')
x.set_title('16,847 regular-season games, 2012-13 to 2025-26. Bars are 95% intervals.',loc='left',x=-.09,fontsize=10.5,color='#52514e',pad=10)
f.tight_layout();f.savefig('out/lead_survival.png');print(t.round(2).to_string())
