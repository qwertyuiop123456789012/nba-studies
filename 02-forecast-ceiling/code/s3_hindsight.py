"""Part 2. UPPER LIMIT, not a forecast: team ratings that know the rest of the season, with each game's fold held out."""
from common import *; import sys; sys.path.insert(0,ROOT+'/pipeline'); import core,matchup as mu,itertools
def season(y):
    T,_=core.load(RAW,y); Z=pd.read_parquet(f'{RAW}/zones_{y}.parquet'); Z=Z.assign(npts=np.nan,npos=np.nan) if y==2019 else Z; T=mu.attach(T,Z); lg=[T.tpm.sum()/T.tpa.sum(),1.03]
    T['cp'],_=mu.clean(T,lg); return T[T.stype==2].reset_index(drop=True)
def folds(g,k=10,seed=7): u=np.unique(g); r=np.random.default_rng(seed).permutation(len(u))%k; return pd.Series(r,index=u).loc[g].values
def held(T,col,lam,hl,seed=7):
    """expected home margin for every game from the other nine folds. hl=None: one rating for the whole season; else two-sided weights by game-days apart."""
    n=len(T); X=np.zeros((n,62)); r=np.arange(n); X[:,0]=1; X[:,1]=T.home-.5; X[r,1+T.tid]=1; X[r,31+T.opp]=1; y=T[col].values.astype(float); f=folds(T.gid.values,seed=seed); pen=np.r_[1e-3,1e-3,np.full(60,lam)]; t=mu.days(T); out=np.zeros(n)
    for k in range(10):
        tr=f!=k; Xt,yt,tt=X[tr],y[tr]-y[tr].mean(),t[tr]
        if hl is None: b=np.linalg.solve(Xt.T@Xt+np.diag(pen),Xt.T@yt); out[~tr]=X[~tr]@b
        else:
            for d in np.unique(t[~tr]): m=(~tr)&(t==d); w=.5**(abs(tt-d)/hl); w=w/w.mean()*(w.sum()**2/(w**2).sum())/len(w) if False else w; out[m]=X[m]@np.linalg.solve((Xt*w[:,None]).T@Xt+np.diag(pen),(Xt*w[:,None]).T@yt)
    s=pd.Series(out,index=T.gid.values); h=T.home.values==1; return s[h]-s[~h].reindex(s[h].index)
if __name__=='__main__':
    Ts={y:season(y) for y in range(2020,2027)}; res=[]
    for col,hl,lam in itertools.product(('pts','cp'),(None,120,60,30),(2,4,8,16,32)):
        a=pd.concat([held(Ts[y],col,lam,hl) for y in (2020,2021,2022,2023)]); H=hist().set_index('gid'); q=H[H.y.between(2020,2023)]; x=a.reindex(q.index); A=np.column_stack([np.ones(len(q)),x,q[SCHED]]); w=np.linalg.lstsq(A,q.margin,rcond=None)[0]; e=q.margin-A@w; res.append((col,hl,lam,(e**2).mean(),e.abs().mean(),w[1]))
    G=pd.DataFrame(res,columns='col hl lam mse mae slope'.split()); G.to_csv('hindsight_tuning.csv',index=False); print(G.sort_values('mse').head(12).round(3).to_string())
    pick={k:G[G.hl.isna() if k=='flat' else G.hl.notna()].sort_values('mse').iloc[0] for k in('flat','drift')}; print(pick)
    H=hist()
    for k,g in pick.items(): H['hr_'+k]=H.gid.map(pd.concat([held(Ts[y],g.col,g.lam,None if g.hl!=g.hl else g.hl) for y in Ts]))
    # second random split, to see whether the answer depends on the folds
    for k,g in pick.items(): H['hr2_'+k]=H.gid.map(pd.concat([held(Ts[y],g.col,g.lam,None if g.hl!=g.hl else g.hl,seed=99) for y in Ts]))
    H[[c for c in H if c.startswith('hr')]+['gid']].to_parquet('hindsight.parquet')
