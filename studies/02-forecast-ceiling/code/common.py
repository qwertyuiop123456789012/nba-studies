import os,numpy as np,pandas as pd
from scipy.stats import norm
ROOT=os.path.dirname(os.path.abspath(__file__)); RAW=ROOT+'/raw'; TEST=(2024,2025,2026)
SCHED=['b2b','km','alt']; STEP=dict(home=['one'],elo=['one','elo'],ratings=['one','rm','elo']+SCHED,luck=['one','rx','elo']+SCHED)
def hist(orig=True):
    H=pd.read_csv(ROOT+'/data/history.csv'); H['one']=1.; H['win']=(H.margin>0).astype(float); H['date']=pd.to_datetime(H.date); return H
def ll(p,w): p=np.clip(p,.01,.99); return -(w*np.log(p)+(1-w)*np.log(1-p))
def walk(H,F,first=2020,years=TEST,ridge=0,mask=None):
    """Weights from earlier seasons only -> forecast margin and win chance for each test season."""
    m=pd.Series(np.nan,index=H.index); p=m.copy()
    for y in years:
        tr=(H.y>=first)&(H.y<y)&(True if mask is None else mask); te=H.y==y; A=H.loc[tr,F].values; b=H.margin[tr].values
        if ridge:
            mu,s=A.mean(0),A.std(0)+1e-9; mu[0],s[0]=0,1; Z=(A-mu)/s; R=np.diag(np.r_[0,np.full(len(F)-1,float(ridge))]); w=np.linalg.solve(Z.T@Z+R,Z.T@b); f=lambda X:((X-mu)/s)@w
        else: w=np.linalg.lstsq(A,b,rcond=None)[0]; f=lambda X:X@w
        sd=(b-f(A)).std(ddof=1); m[te]=f(H.loc[te,F].values); p[te]=norm.cdf(m[te]/sd)
    return m,p
def boot(d,n=10000,seed=0,q=(2.5,97.5)):
    d=np.asarray(d,float); g=np.random.default_rng(seed); c=np.concatenate([d[g.integers(0,len(d),(200,len(d)))].mean(1) for _ in range(n//200)]); return d.mean(),*np.percentile(c,q)
def bootdate(d,dates,n=10000,seed=1):
    k,u=pd.factorize(dates); s=np.bincount(k,d); c=np.bincount(k); g=np.random.default_rng(seed); i=g.integers(0,len(u),(n,len(u))); return np.percentile(s[i].sum(1)/c[i].sum(1),(2.5,97.5))
