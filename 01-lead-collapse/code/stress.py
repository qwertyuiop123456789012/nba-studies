from survival import *
import statsmodels.formula.api as smf
G=pd.read_parquet('out/games.parquet');G['spread']=G.spread.astype(float)
M=G[G.ok&(G.season_type==2)&G.season.between(2013,2026)&G.spread.notna()].copy()
print('--- separate code (statsmodels)')
for cp in CPS:
    f=smf.ols(f'final~{cp}+spread+C(season)',M).fit(cov_type='HC1');print(cp,f.params[cp].round(4),f.conf_int().loc[cp].round(4).tolist())
print('--- independent closing lines, before tip only')
L=pd.read_parquet('data/lines.parquet');L['game_id']=L.game_id.astype('int64')
L=L[pd.to_datetime(L.snapshot,utc=True)<=pd.to_datetime(L.commence_time,utc=True)].drop_duplicates('game_id')
C=M.merge(L[['game_id','home_team_spread']].rename(columns={'home_team_spread':'cl'}).assign(cl=lambda d:d.cl.astype(float)),on='game_id')
for c in('cl','spread'):
    a=slope(C,'half',c,B=500);print(c,a['n'],round(a['b'],3),round(a['lo'],3),round(a['hi'],3))
print('does spread know the first half? half~spread by season group:')
for lo,hi in((2013,2019),(2020,2026)):
    q=M[M.season.between(lo,hi)];print(lo,hi,'half on spread',np.polyfit(q.spread,q.half,1).round(3),'avg miss of spread',(q.final-q.spread).abs().mean().round(2),'corr',np.corrcoef(q.spread,q.half)[0,1].round(3))
print('--- hand check');x=M[M.half.abs()==20].iloc[[0,-1]];print(x[['game_id','season','home_id','away_id','half_h','half_a','endq3_h','endq3_a','home_score','away_score','spread']].to_string())
print('--- EXPLORATORY: by size of halftime lead')
for a,b in((0,5),(6,10),(11,15),(16,20),(21,45)):
    q=M[M.half.abs().between(a,b)];s=np.sign(q.half);adj=q.final*s-.5*q.spread*s
    print(a,b,len(q),'lead',(q.half*s).mean().round(1),'final',(q.final*s).mean().round(1))
for a,b in((0,10),(11,45)):
    q=M[M.half.abs().between(a,b)];r=slope(q,'half',B=500);print('slope within |lead|',a,b,round(r['b'],3),round(r['lo'],3),round(r['hi'],3))
print('--- EXPLORATORY: when do points come back? halftime up 16-24, even teams')
for y in('midq3','endq3','final'):
    t=band(M,'half',y=y,B=500);print(y,round(t['est'],2),round(t['lo'],2),round(t['hi'],2))
r=slope(M,'half',y='endq3',B=500);print('slope half->endq3',r['b'],r['lo'],r['hi'])
print('--- regular vs playoffs gap')
P=G[G.ok&(G.season_type==3)&G.season.between(2013,2026)&G.spread.notna()]
rg=np.random.default_rng(5)
for cp in CPS:
    a=slope(M,cp,B=1000,seed=11);b=slope(P,cp,B=1000,seed=12);d=b['b']-a['b'];se=(a['se']**2+b['se']**2)**.5;print(cp,round(d,3),round(d-1.96*se,3),round(d+1.96*se,3))
for w in(2,3,6): t=band(M,'half',w=w,B=300);print('band width',w,t['n'],round(t['est'],2),round(t['lo'],2),round(t['hi'],2))
q=leader(M,'half');print('up-20 half: finished with 20+',(q.y>=20).mean().round(3),'lost',(q.y<0).mean().round(3),'10/90 pct',np.percentile(q.y,[10,90]))
