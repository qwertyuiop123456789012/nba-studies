import numpy as np,pandas as pd,sys
from math import erf
from scipy.stats import norm
G=pd.read_parquet('out/games.parquet');G['spread']=G.spread.astype(float)
M=G[G.ok&(G.season_type==2)&G.season.between(2013,2026)&G.spread.notna()].copy()
for c in('home_id','away_id','season'):M[c]=M[c].astype(int)
L=pd.read_parquet('data/lines.parquet');L['game_id']=L.game_id.astype('int64');M=M.merge(L[['game_id','over_under']].drop_duplicates('game_id'),on='game_id',how='left')
z=lambda v:(v-v.mean())/v.std()
def prof(mode,reb='allowed'):
    c=pd.read_parquet(f'out/channels_{mode}.parquet');k=c.gp>=10;c=c[k].copy()
    for x in('oTS','dTS','oTOV','dTOV','oOREB','dOREB'):c['z'+x]=z(c[x])
    rb=c.dOREB if reb=='allowed' else c.dOREB-c.oOREB
    c['P']=z(z(rb)+z(c.oTOV-c.dTOV));c['H']=z(c.dTS-c.oTS)
    c['xpts']=c.muPTS+0;return c
def attach(M,c,cols):
    a=c[['game_id','team_id']+cols]
    m=M.merge(a.rename(columns={'team_id':'home_id',**{k:'h_'+k for k in cols}}),on=['game_id','home_id']).merge(a.rename(columns={'team_id':'away_id',**{k:'a_'+k for k in cols}}),on=['game_id','away_id'])
    return m
def lead(m,cp,cols,lo=10,hi=99,ctrl=True):
    q=m[m[cp].abs().between(lo,hi)];s=np.sign(q[cp]).to_numpy();H=s>0
    d=pd.DataFrame({'S':(q[cp]*s-q.final*s).to_numpy(float),'lead':(q[cp]*s).to_numpy(float),'E':(q.spread*s).to_numpy(float),'season':q.season.to_numpy(),'team':np.where(H,q.home_id,q.away_id),'home':H.astype(float)})
    for k in cols:
        d['L_'+k]=np.where(H,q['h_'+k],q['a_'+k]).astype(float);d['T_'+k]=np.where(H,q['a_'+k],q['h_'+k]).astype(float)
    if 'T' in q:d['T']=q['T'].to_numpy()
    return d
def wls(y,X,s,w):
    k=s.max()+1;W=np.bincount(s,w,k);Z=np.column_stack([y,X]);mu=np.stack([np.bincount(s,w*Z[:,j],k) for j in range(Z.shape[1])],1)/np.maximum(W,1e-9)[:,None]
    Z=Z-mu[s];A=Z[:,1:];return np.linalg.solve(A.T@(A*w[:,None]),A.T@(w*Z[:,0]))
def boot(y,X,season,cl=None,B=2000,seed=0):
    s=pd.factorize(season)[0];r=np.random.default_rng(seed);n=len(y);y=np.asarray(y,float);X=np.asarray(X,float);est=wls(y,X,s,np.ones(n));out=np.empty((B,X.shape[1]))
    if cl is None: idx=[np.flatnonzero(s==k) for k in range(s.max()+1)]
    else: c=pd.factorize(cl)[0];C=c.max()+1
    for b in range(B):
        if cl is None:
            w=np.zeros(n)
            for i in idx:w[i]=r.multinomial(len(i),np.full(len(i),1/len(i)))
        else:w=r.multinomial(C,np.full(C,1/C))[c].astype(float)
        out[b]=wls(y,X,s,w)
    return est,out
ci=lambda v:np.percentile(v,[2.5,97.5]).round(3).tolist()
R={}
def H2(tag,d,extra=['lead','E']):
    X=d[['L_P','L_H','T_P','T_H']+extra];e,b=boot(d.S,X,d.season,d.season*100+d.team);se=b.std(0)
    R[tag]=dict(n=len(d),P=e[0],P_ci=ci(b[:,0]),H=e[1],H_ci=ci(b[:,1]),diff=e[0]-e[1],diff_ci=ci(b[:,0]-b[:,1]),TP=e[2],TP_ci=ci(b[:,2]),TH=e[3],TH_ci=ci(b[:,3]),meanS=d.S.mean(),seP=se[0],seD=(b[:,0]-b[:,1]).std(),mdeP=2.8*se[0],mdeD=2.8*(b[:,0]-b[:,1]).std())
    x=R[tag];print(f"H2 {tag:22s} n={x['n']} P={x['P']:.3f}{x['P_ci']} H={x['H']:.3f}{x['H_ci']} P-H={x['diff']:.3f}{x['diff_ci']} | trailer P={x['TP']:.3f}{x['TP_ci']} H={x['TH']:.3f}{x['TH_ci']} | mean S {x['meanS']:.2f} MDE P {x['mdeP']:.2f} diff {x['mdeD']:.2f}",flush=True)
SIX=['zoTS','zdTS','zoTOV','zdTOV','zoOREB','zdOREB']
c=prof('asof');m=attach(M,c,['P','H']+SIX+['oPTS','dPTS','muPTS']);d=lead(m,'half',['P','H']+SIX)
H2('MAIN',d)
H2('reb differential',lead(attach(M,prof('asof','diff'),['P','H']),'half',['P','H']))
cl=prof('loo');H2('rest-of-season channels',lead(attach(M,cl,['P','H']),'half',['P','H']))
H2('no spread control',d,['lead'])
for cp in('midq3','endq3'):H2(cp,lead(m,cp,['P','H']))
a=lead(m,'half',['P','H'],lo=1);X=np.column_stack([a.L_P*a.lead/20,a.L_H*a.lead/20,a.T_P*a.lead/20,a.T_H*a.lead/20,a.lead,a.E]);e,b=boot(a.S,X,a.season,a.season*100+a.team);print('H2 proportional, all leads, points per 20 of lead: P',e[0].round(3),ci(b[:,0]),'H',e[1].round(3),ci(b[:,1]),'diff',(e[0]-e[1]).round(3),ci(b[:,0]-b[:,1]),len(a));R['prop']=dict(n=len(a),P=e[0],P_ci=ci(b[:,0]),H=e[1],H_ci=ci(b[:,1]),diff=e[0]-e[1],diff_ci=ci(b[:,0]-b[:,1]))
X=d[['L_'+k for k in SIX]+['T_'+k for k in SIX]+['lead','E']];e,b=boot(d.S,X,d.season,d.season*100+d.team);p=2*norm.sf(np.abs(e/b.std(0)))[:12]
o=np.argsort(p[:6]);h=np.empty(6);run=0
for i,j in enumerate(o):run=max(run,min(1,p[j]*(6-i)));h[j]=run
six=pd.DataFrame({'ch':SIX,'est':e[:6],'lo':np.percentile(b[:,:6],2.5,axis=0),'hi':np.percentile(b[:,:6],97.5,axis=0),'p':p[:6],'holm':h,'tr':e[6:12],'tr_lo':np.percentile(b[:,6:12],2.5,axis=0),'tr_hi':np.percentile(b[:,6:12],97.5,axis=0)});six.to_csv('out/six.csv',index=False);print(six.round(3).to_string())
print('corr leader P,H,E',d[['L_P','L_H','E']].corr().round(2).values.tolist())
# ---------- H3
def H3(tag,q,cp='half',Tn='T',gv=False):
    X=[q[cp],q.spread,q[Tn],q[cp]*q[Tn]]+([q.spread*q[Tn]] if gv else []);e,b=boot(q.final,np.column_stack(X),q.season);R['H3 '+tag]=dict(n=len(q),b=e[0],b_ci=ci(b[:,0]),h=e[3],h_ci=ci(b[:,3]),mde=2.8*b[:,3].std());print(f"H3 {tag:24s} n={len(q)} slope {e[0]:.3f} lead x T {e[3]:.4f} {ci(b[:,3])} MDE {2.8*b[:,3].std():.3f}",flush=True)
ou=M[M.over_under.notna()].copy();ou['T']=ou.groupby('season').over_under.transform(z);H3('MAIN over/under',ou)
H3('g varies too',ou,gv=True)
for cp in('midq3','endq3'):H3(cp,ou,cp)
m['xt']=2*m.h_muPTS+m.h_oPTS+m.h_dPTS+m.a_oPTS+m.a_dPTS;m['T']=m.groupby('season').xt.transform(z);H3('expected total, 14 seasons',m)
print('corr xt with OU',m[['xt','over_under']].corr().iloc[0,1].round(3))
M['tot']=(M.home_score+M.away_score).astype(float);M['T']=M.groupby('season').tot.transform(z);H3('ACTUAL total (circular)',M)
for nm,q in(('bottom third',ou[ou['T']<=ou['T'].quantile(1/3)]),('top third',ou[ou['T']>=ou['T'].quantile(2/3)])):
    e,b=boot(q.final,q[['half','spread']],q.season);print('H3',nm,len(q),e[0].round(3),ci(b[:,0]),'mean OU',q.over_under.mean().round(1));R['H3 '+nm]=dict(n=len(q),b=e[0],b_ci=ci(b[:,0]),ou=q.over_under.mean())
m2=attach(ou.drop(columns=[]),c,['P','H']);d2=lead(m2,'half',['P','H']);X=np.column_stack([d2.L_P,d2.L_H,d2.L_P*d2['T'],d2.L_H*d2['T'],d2['T'],d2.T_P,d2.T_H,d2.lead,d2.E]);e,b=boot(d2.S,X,d2.season,d2.season*100+d2.team);print('P x T',e[2].round(3),ci(b[:,2]),'H x T',e[3].round(3),ci(b[:,3]),len(d2));R['PxT']=dict(P=e[2],ci=ci(b[:,2]),n=len(d2))
# ---------- step 4
tr=M[M.season<=2023];te=M[M.season>=2024]
def ols(q,b=None,g=None,cp='half'):
    y=q.final.to_numpy(float);A=np.column_stack([np.ones(len(q)),q[cp],q.spread]).astype(float)
    if b is not None:mu=b*A[:,1]+g*A[:,2];return np.array([0,b,g]),np.sqrt(((y-mu)**2).mean())
    k=np.linalg.lstsq(A,y,rcond=None)[0];return k,np.sqrt(((y-A@k)**2).mean())
pr={}
for nm,(k,sd) in{'walk':ols(tr,1.,.5),'revert':ols(tr)}.items():
    mu=k[0]+k[1]*te.half.to_numpy(float)+k[2]*te.spread.to_numpy(float);p=norm.cdf(mu/sd);w=(te.final>0).to_numpy(float);ll=-(w*np.log(p)+(1-w)*np.log(1-p));pr[nm]=(ll,mu,p,sd);print('step4',nm,'coef',k.round(3),'sd',sd.round(2),'logloss',ll.mean().round(4),'miss',np.abs(te.final-mu).mean().round(3))
df=pr['walk'][0]-pr['revert'][0];r=np.random.default_rng(3);bb=[df[r.integers(0,len(df),len(df))].mean() for _ in range(2000)];print('walk minus revert logloss',df.mean().round(5),np.percentile(bb,[2.5,97.5]).round(5),'n',len(df))
R['step4']=dict(diff=df.mean(),ci=np.percentile(bb,[2.5,97.5]).tolist(),n=len(df),walk=pr['walk'][0].mean(),rev=pr['revert'][0].mean())
s=np.sign(te.half).to_numpy();k=te.half.abs().between(16,24).to_numpy()
print('up16-24 test n',k.sum(),'actual final',(te.final*s)[k].mean().round(2),'lost',((te.final*s)[k]<0).mean().round(4),'sd resid')
for nm,v in pr.items():
    print(nm,'pred final',(v[1]*s)[k].mean().round(2),'pred lost',np.where(s>0,1-v[2],v[2])[k].mean().round(4))
for cp,t in(('half',24),('midq3',18),('endq3',12)):
    e,b=boot(M.final,M[[cp,'spread']],M.season,B=1000);kk=-np.log(b[:,0])/t*100;print('pull-back %/min',cp,(-np.log(e[0])/t*100).round(3),ci(kk))
import json;json.dump(R,open('out/tests.json','w'),default=float,indent=1)
