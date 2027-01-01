"""Part 1A. Split margin variance: lasting strength, strength that drifts, style clashes between a pair, luck. Uses the whole season, so it is a measurement, not a forecast."""
from common import *; from scipy.optimize import minimize; import json
H=pd.read_parquet('all.parquet'); FX=['one']+SCHED
def prep(y,FX):
    h=H[H.y==y]; n=len(h); t=(h.date-h.date.min()).dt.days.values.astype(float); S=np.zeros((n,31)); S[np.arange(n),h.h_t]=1; S[np.arange(n),h.a_t]=-1
    same=S@S.T; k=h[['h_t','a_t']].values; lo=k.min(1)*100+k.max(1); sg=np.where(k[:,0]<k[:,1],1,-1); pair=(lo[:,None]==lo[None])*np.outer(sg,sg)
    return dict(t=t,same=same,dt=abs(t[:,None]-t[None]),pair=pair.astype(float),X=h[FX].values.astype(float),m=h.margin.values,n=n)
def nll(th,Ds,use):
    v0,v1,vp,ve=np.exp(th[:4]); rho=np.exp(th[4]); 
    if not use[0]: v1=0.
    if not use[1]: vp=0.
    tot=0.
    for D in Ds:
        K=v0*D['same']+v1*D['same']*np.exp(-D['dt']/rho)+vp*D['pair']; K[np.diag_indices(D['n'])]+=ve
        try: L=np.linalg.cholesky(K)
        except np.linalg.LinAlgError: return 1e12
        A=np.linalg.solve(L,np.column_stack([D['X'],D['m']])); X,m=A[:,:-1],A[:,-1]; G=X.T@X; b=np.linalg.solve(G,X.T@m); r=m-X@b; tot+=np.log(np.diag(L)).sum()+.5*r@r+.5*np.linalg.slogdet(G)[1]
    return tot
def fit(ys,FX,use):
    Ds=[prep(y,FX) for y in ys]; best=None
    for r0 in(20.,80.):
        x0=np.array([np.log(20),np.log(5) ,np.log(2),np.log(180),np.log(r0)]); free=[0]+([1,4] if use[0] else [])+([2] if use[1] else [])+[3]; free=sorted(free)
        def f(z): th=x0.copy(); th[free]=z; th[4]=np.clip(th[4],1,6); return nll(th,Ds,use)
        o=minimize(f,x0[free],method='Nelder-Mead',options=dict(maxiter=260,xatol=.02,fatol=.02)); th=x0.copy(); th[free]=o.x
        if best is None or o.fun<best[0]: best=(o.fun,th)
        if not use[0]: break
    v0,v1,vp,ve=np.exp(best[1][:4]); return dict(nll=best[0],flat=v0,drift=v1 if use[0] else 0,pair=vp if use[1] else 0,luck=ve,days=np.exp(best[1][4]) if use[0] else None),Ds
ids=pd.concat([pd.read_parquet(f'{RAW}/team_{y}.parquet',columns=['team_abbreviation','team_id']) for y in(2019,2024)]).drop_duplicates('team_abbreviation').set_index('team_abbreviation').team_id.astype(int); H['h_t'],H['a_t']=H.home.map(ids),H.away.map(ids); print('unmatched',H.h_t.isna().sum()+H.a_t.isna().sum())
out={}; import sys
def hess(r,Ds,use):
    th=np.log([max(r['flat'],1e-3),max(r['drift'],1e-3),1.,r['luck'],r['days'] or 40.]); ix=[0]+([1,4] if use[0] else [])+[3]; ix=sorted(ix); e=.08; n=len(ix); Hs=np.zeros((n,n)); f=lambda d:nll(th+d,Ds,use); u=np.eye(5)[ix]*e; f0=f(0)
    for i in range(n):
        for j in range(i,n): Hs[i,j]=Hs[j,i]=(f(u[i]+u[j])-f(u[i]-u[j])-f(u[j]-u[i])+f(-u[i]-u[j]))/(4*e*e) if i!=j else (f(u[i])-2*f0+f(-u[i]))/e**2
    C=np.linalg.inv(Hs); return r['luck']*np.exp(np.array([-1.96,1.96])*np.sqrt(C[ix.index(3),ix.index(3)]))
for nm,ys,labs in(('test 2024-26',TEST,('flat','drift','drift+pair','drift, tonight lineup')),('earlier 2020-23',(2020,2021,2022,2023),('flat','drift'))):
    for lab in labs:
        fx=FX+['dn'] if 'lineup' in lab else FX; use=(int(lab!='flat'),int('pair' in lab)); r,Ds=fit(ys,fx,use)
        if use!=(1,1): r['lo'],r['hi']=hess(r,Ds,use)
        out[f'{nm}|{lab}']=r; print(nm,lab,{k:round(float(v),2) for k,v in r.items() if v is not None},'gap var',round(2*(r['flat']+r['drift']),1),'luck sd',round(r['luck']**.5,2),flush=True); json.dump(out,open('variance.json','w'),indent=1,default=float)
# does the method find the truth on made-up seasons? truth: flat 27.5, drift 10.5 (46 days), luck 180
Ds=[prep(y,FX) for y in TEST]
for s in range(3):
    g=np.random.default_rng(s)
    for D in Ds: K=27.5*D['same']+10.5*D['same']*np.exp(-D['dt']/46.)+180*np.eye(D['n']); D['m']=np.linalg.cholesky(K+1e-8*np.eye(D['n']))@g.normal(size=D['n'])
    o=minimize(lambda z:nll(np.array([z[0],z[1],0,z[2],np.clip(z[3],1,6)]),Ds,(1,0)),np.log([20,5,170,30]),method='Nelder-Mead',options=dict(maxiter=150,xatol=.03,fatol=.03)); e=np.exp(o.x); print('made-up seasons',s,'luck',e[2].round(1),'gap var (truth 76)',(2*(e[0]+e[1])).round(1),flush=True)
