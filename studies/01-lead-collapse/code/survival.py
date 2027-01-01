import numpy as np,pandas as pd
CPS=['half','midq3','endq3']; NAME={'half':'Halftime','midq3':'6:00 left in Q3','endq3':'End of Q3'}
def demean(A,s):                       # season constants, by subtracting season averages
    n=np.bincount(s); out=np.empty_like(A)
    for j in range(A.shape[1]): out[:,j]=A[:,j]-(np.bincount(s,A[:,j])/np.maximum(n,1))[s]
    return out
def fit(y,X,s):
    Z=demean(np.column_stack([y,X]).astype(float),s); return np.linalg.lstsq(Z[:,1:],Z[:,0],rcond=None)[0]
def codes(d): return pd.factorize(d.season,sort=True)[0]
def slope(d,cp,ctrl='spread',y='final',B=2000,seed=1,cluster=False):
    s=codes(d);X=d[[cp]+([ctrl] if ctrl else [])].to_numpy(float);Y=d[y].to_numpy(float)
    est=fit(Y,X,s);r=np.random.default_rng(seed);bs=[]
    by=[np.flatnonzero(s==k) for k in range(s.max()+1)]
    for _ in range(B):
        if cluster:
            pick=r.integers(0,len(by),len(by));i=np.concatenate([by[k] for k in pick]);ss=np.concatenate([np.full(len(by[k]),j) for j,k in enumerate(pick)])
        else: i=np.concatenate([b[r.integers(0,len(b),len(b))] for b in by]);ss=s[i]
        bs.append(fit(Y[i],X[i],ss))
    lo,hi=np.percentile(bs,[2.5,97.5],axis=0)
    return dict(n=len(d),b=est[0],lo=lo[0],hi=hi[0],g=est[1] if ctrl else np.nan,glo=lo[1] if ctrl else np.nan,ghi=hi[1] if ctrl else np.nan,se=np.std(bs,axis=0)[0])
def leader(d,cp,ctrl='spread',at=20,w=4,y='final'):
    q=d[d[cp].abs().between(at-w,at+w)];sg=np.sign(q[cp]);
    return pd.DataFrame({'y':q[y]*sg,'L':q[cp]*sg-at,'c':q[ctrl]*sg if ctrl else 0.,'season':q.season})
def band(d,cp,ctrl='spread',at=20,w=4,B=2000,seed=2,y='final'):
    q=leader(d,cp,ctrl,at,w,y);s=codes(q);k=s.max()+1
    def f(q_,s_):
        D=np.eye(k)[s_][:,1:];D=D-D.mean(0)
        X=np.column_stack([np.ones(len(q_)),q_[:,1]]+([q_[:,2]] if ctrl else [])+[D]);return np.linalg.lstsq(X,q_[:,0],rcond=None)[0][0]
    A=q[['y','L','c']].to_numpy(float);r=np.random.default_rng(seed);bs=[]
    for _ in range(B):
        i=r.integers(0,len(A),len(A));bs.append(f(A[i],s[i]))
    lo,hi=np.percentile(bs,[2.5,97.5]);return dict(n=len(q),est=f(A,s),lo=lo,hi=hi,won=(q.y>0).mean(),raw=q.y.mean(),sd=q.y.std())
