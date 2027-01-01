import json
from survival import *
G=pd.read_parquet('out/games.parquet');G['spread']=G.spread.astype(float)
ok=G[G.ok];M=ok[(ok.season_type==2)&ok.season.between(2013,2026)&ok.spread.notna()].copy()
allr=G[(G.season_type==2)&G.season.between(2013,2026)]
print('completed regular-season games',len(allr),'used',len(M),'dropped',len(allr)-len(M))
print('sanity: final on spread slope',np.polyfit(M.spread,M.final,1).round(3),'elo',np.polyfit(M.elo,M.final,1).round(3))
E_=ok[(ok.season_type==2)&ok.season.between(2004,2026)]
P=ok[(ok.season_type==3)&ok.season.between(2013,2026)&ok.spread.notna()]
R=[]
def add(tag,d,cp,**k):
    a=slope(d,cp,**k);R.append(dict(check=tag,cp=cp,**a));print(f"{tag:34s}{NAME[cp]:17s} n={a['n']:6d} b={a['b']:.3f} [{a['lo']:.3f}, {a['hi']:.3f}] g={a['g']:.3f} [{a['glo']:.3f}, {a['ghi']:.3f}]",flush=True)
for cp in CPS: add('MAIN spread',M,cp)
for cp in CPS: add('resample whole seasons',M,cp,cluster=True)
for cp in CPS: add('Elo, same games',M,cp,ctrl='elo')
for cp in CPS: add('Elo, 2003-04 on',E_,cp,ctrl='elo')
for cp in CPS: add('no strength control',M,cp,ctrl=None)
for cp in CPS: add('regulation margin',M,cp,y='reg')
for cp in CPS: add('playoffs',P,cp)
pd.DataFrame(R).to_csv('out/slopes.csv',index=False)
T=[]
for nm,d in(('regular',M),('playoffs',P)):
  for cp in CPS:
    b=band(d,cp);b0=band(d,cp,None);T.append(dict(set=nm,cp=cp,**b,nc=b0['est']));print(f"up 20 {nm} {NAME[cp]:17s} n={b['n']} even teams {b['est']:.2f} [{b['lo']:.2f},{b['hi']:.2f}] raw {b['raw']:.2f} won {b['won']:.3f} sd {b['sd']:.1f}",flush=True)
pd.DataFrame(T).to_csv('out/up20.csv',index=False)
Y=[]
for y,d in M.groupby('season'):
    for cp in CPS:
        a=slope(d,cp,B=1000);Y.append(dict(season=y,cp=cp,**a))
Y=pd.DataFrame(Y);Y.to_csv('out/by_season.csv',index=False)
print(Y[Y.cp=='half'][['season','n','b','lo','hi']].round(3).to_string())
for cp in CPS:
    q=Y[Y.cp==cp];w=1/q.se**2;x=q.season-2019.5;xm=(w*x).sum()/w.sum();t=(w*(x-xm)*q.b).sum()/(w*(x-xm)**2).sum();se=1/np.sqrt((w*(x-xm)**2).sum());print('trend per season',cp,round(t,4),[round(t-1.96*se,4),round(t+1.96*se,4)])
