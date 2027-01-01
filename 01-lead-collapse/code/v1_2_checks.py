"""Numbers added in paper v1.2, after the skeptic's first review. None was planned. Prints to the screen only.
Needs out/games.parquet (build.py) and data/lines.parquet."""
from survival import *
from scipy.stats import norm
G=pd.read_parquet('out/games.parquet');G['spread']=G.spread.astype(float);G['game_id']=G.game_id.astype('int64')
Y=G[G.season.between(2013,2026)];M=Y[Y.ok&(Y.season_type==2)&Y.spread.notna()].copy()
def draws(d,f,B=2000,seed=0):            # f(rows) with games resampled within season
    s=codes(d);by=[np.flatnonzero(s==k) for k in range(s.max()+1)];r=np.random.default_rng(seed)
    b=[f(np.concatenate([i[r.integers(0,len(i),len(i))] for i in by])) for _ in range(B)];return f(np.arange(len(d))),*np.percentile(b,[2.5,97.5])

print('--- 1. how often teams up 16 to 24 at halftime won, all matchups')
q=leader(M,'half');w=(q.y>0).to_numpy(float);print(len(q),'games','%.1f%% [%.1f, %.1f]'%tuple(100*v for v in draws(q,lambda i:w[i].mean())))

print('--- 2. H3 with and without over/unders stamped after the listed start')
L=pd.read_parquet('data/lines.parquet');L['game_id']=L.game_id.astype('int64');L=L.drop_duplicates('game_id')
L['late']=(pd.to_datetime(L.snapshot,utc=True)-pd.to_datetime(L.commence_time,utc=True)).dt.total_seconds()/60
D=M.merge(L[['game_id','over_under','late']],on='game_id');D=D[D.over_under.notna()];print('late',(D.late>0).sum(),'of',len(D),'| by more than 2 minutes',(D.late>2).sum(),'| more than 30',(D.late>30).sum())
for nm,d in(('all',D),('stamped before the start',D[~(D.late>0)])):
    T=d.groupby('season').over_under.transform(lambda v:(v-v.mean())/v.std()).to_numpy(float);h=d.half.to_numpy(float);X=np.column_stack([h,d.spread,T,h*T]);y=d.final.to_numpy(float);s=codes(d)
    print(f'{nm:25s} n={len(d)} lead x total','%.4f [%.4f, %.4f]'%draws(d,lambda i:fit(y[i],X[i],s[i])[3]))

print('--- 3. what counts as a regular-season game')
cup=[401607495,401734908,401809839]       # NBA Cup finals of December 2023, 2024 and 2025
print('Cup finals in the sample',M.game_id.isin(cup).sum(),'| slope with them %.4f, without %.4f'%(slope(M,'half',B=2)['b'],slope(M[~M.game_id.isin(cup)],'half',B=2)['b']),'| play-in games, in neither sample',(Y.season_type==5).sum())

print('--- 4. do small and big leads keep the same share?')
for nm,d in(('10 or less',M[M.half.abs()<=10]),('11 or more',M[M.half.abs()>10])): a=slope(d,'half');print(f"{nm:11s} n={len(d)} slope {a['b']:.3f} [{a['lo']:.3f}, {a['hi']:.3f}]")
h=M.half.to_numpy(float);X=np.column_stack([h,h*np.abs(h)/20,M.spread]);y=M.final.to_numpy(float);s=codes(M);print('curve term: change in the share kept, from a lead of 0 to 20','%.3f [%.3f, %.3f]'%draws(M,lambda i:fit(y[i],X[i],s[i])[1]))

print('--- 5. random walk against a rival with no home-court constant')
tr,te=M[M.season<=2023],M[M.season>=2024];won=(te.final>0).to_numpy(float)
def ll(k):
    sd=(tr.final-(k[0]+k[1]*tr.half+k[2]*tr.spread)).std();p=norm.cdf(((k[0]+k[1]*te.half+k[2]*te.spread)/sd).to_numpy(float));return -(won*np.log(p)+(1-won)*np.log(1-p))
A=tr[['half','spread']].to_numpy(float);f=tr.final.to_numpy(float);c=np.linalg.lstsq(np.column_stack([np.ones(len(A)),A]),f,rcond=None)[0];n=np.linalg.lstsq(A,f,rcond=None)[0]
print('home-court constant in the rival %.3f points'%c[0],'| walk minus rival, log loss: with it %.4f, without it %.4f'%((ll((0,1,.5))-ll(c)).mean(),(ll((0,1,.5))-ll((0,*n))).mean()),'on',len(te),'games')
