from common import *
F=pd.read_parquet('feats.parquet'); H=hist().merge(F.drop(columns=['y','date','h','a','st']),on='gid',how='left',suffixes=('','_n')).merge(pd.read_parquet('hindsight.parquet'),on='gid',how='left')
q=(H.vegas.notna()&H.y.isin(TEST)).values; LK=STEP['luck']; TRUE=LK+['dn','tal']; PREV=LK+['dnp','talp']
sc=lambda r:(ll(r[1],H.win)[q].values,(H.margin-r[0]).abs()[q].values,((r[1]>.5)==(H.win>0))[q].mean(),((H.margin-r[0])**2)[q].mean())
fmt=lambda d:'%.4f (%.4f to %.4f)'%d
def cmpr(n,a,b): print(f'{n:52s} log loss {fmt(boot(b[0]-a[0]))} | avg miss {fmt(boot(b[1]-a[1]))}')
base=sc(walk(H,LK)); prev=sc(walk(H,PREV)); true=sc(walk(H,TRUE))
print('=== C1: hindsight (UPPER LIMITS)')
def show(n,r): print(f'{n:52s} ll {r[0].mean():.4f} miss {r[1].mean():.3f} win {r[2]:.4f} rmse {r[3]**.5:.2f}')
show('step 4, real forecast, no lineups',base); show('step 6 true lineup',true); HS={}
for k in('hr_flat','hr_drift','hr2_flat','hr2_drift'):
    HS[k]=sc(walk(H,['one',k]+SCHED)); show(k+' only',HS[k]); cmpr('   cut vs step 4',base,HS[k])
    a=sc(walk(H,LK+[k])); HS[k+'+']=a; show(k+' + as-of ratings + elo',a); cmpr('   cut vs step 4',base,a)
    b=sc(walk(H,TRUE+[k])); HS[k+'L']=b; show(k+' + true lineup',b); cmpr('   gain vs step 6 (C3 limit b)',true,b)
both=sc(walk(H,TRUE+['hr_flat','hr_drift'])); show('both hindsight + true lineup',both); cmpr('   vs step 6',true,both)
print('=== C3'); L=prev[0]-true[0]; print('value of who plays',fmt(boot(L)),'miss',fmt(boot(prev[1]-true[1])))
new=['cm','rxpace']+[c for c in F if c.startswith('c_')]+['dv','l5','l10','net','luckw','o3','t3','rest','g4','g7','trip','cont','tal10','top1','top3','bench']+[f'part{j}' for j in range(6)]+['out','rm']
H['home_split']=H.h_hsplit+0; H['alt_b2b']=H.alt*H.a_g4; H['rx_early']=H.rx*np.clip(1-np.minimum(H.h_n,H.a_n)/20,0,1); H['tal_early']=H.tal*np.clip(1-np.minimum(H.h_n,H.a_n)/20,0,1); new+=['home_split','alt_b2b','rx_early','tal_early']; new=[c for c in dict.fromkeys(new) if c not in TRUE]; H[new]=H[new].fillna(0); print(len(new),'extra ideas')
def sink(B,lam,years,first=2020):
    m=pd.Series(np.nan,index=H.index); p=m.copy()
    for y in years:
        tr=((H.y>=first)&(H.y<y)).values; te=(H.y==y).values; A=H.loc[tr,B+new].values; mu_,s=A.mean(0),A.std(0)+1e-9; mu_[0],s[0]=0,1; Z=(A-mu_)/s; pen=np.r_[np.zeros(len(B)),np.full(len(new),lam)]; w=np.linalg.solve(Z.T@Z+np.diag(pen),Z.T@H.margin[tr]); sd=np.sqrt(((H.margin[tr]-Z@w)**2).mean()); m[te]=((H.loc[te,B+new].values-mu_)/s)@w; p[te]=norm.cdf(m[te]/sd)
    return m,p
tune=[]
for lam in(10,100,300,1000,3000,10000,30000,1e6):
    m,p=sink(TRUE,lam,(2022,2023)); z=H.y.isin((2022,2023)); tune.append((lam,ll(p,H.win)[z].mean()))
print('tuning 2021-22, 2022-23',[(a,round(b,4)) for a,b in tune]); lam=min(tune,key=lambda t:t[1])[0]; print('picked',lam)
K=sc(sink(TRUE,lam,TEST)); show('everything else at once',K); cmpr('   gain vs step 6 (C3 limit a)',true,K)
for l2 in(100,1000,3000): cmpr(f'   same, penalty {l2} (exploratory)',true,sc(sink(TRUE,l2,TEST)))
from sklearn.ensemble import HistGradientBoostingRegressor as HG
m=pd.Series(np.nan,index=H.index); p=m.copy(); m0,_=walk(H,TRUE,years=(2024,2025,2026))
for y in TEST:
    tr=((H.y>=2020)&(H.y<y)).values; te=(H.y==y).values; w=np.linalg.lstsq(H.loc[tr,TRUE].values,H.margin[tr],rcond=None)[0]; r=H.margin[tr]-H.loc[tr,TRUE].values@w; g=HG(max_depth=3,learning_rate=.02,max_iter=150,min_samples_leaf=100,random_state=0).fit(H.loc[tr,TRUE+new],r); m[te]=m0[te]+g.predict(H.loc[te,TRUE+new]); p[te]=norm.cdf(m[te]/r.std())
cmpr('   boosted trees on the leftovers (exploratory)',true,sc((m,p)))
print('--- who plays minus the rest (positive = who plays is worth more)')
for n,b in(('(a) everything else',K),('(b) hindsight flat',HS['hr_flatL']),('(b) hindsight drift',HS['hr_driftL']),('(b) both hindsight',both)): print(f'{n:30s}',fmt(boot(L-(true[0]-b[0]))),'dates',np.round(bootdate(L-(true[0]-b[0]),H.date[q].values),4))
print('=== C2')
V=H.vegas.notna()
def withlines(Fs,years=TEST): return sc(walk(H,Fs,years=years,mask=V))
H['pm']=np.nan
for y in range(2021,2027): tr=(H.y>=2020)&(H.y<y); te=H.y==y; H.loc[te,'pm']=H.loc[te,TRUE].values@np.linalg.lstsq(H.loc[tr,TRUE].values,H.margin[tr],rcond=None)[0]
H['ppm']=np.nan
for y in range(2021,2027): tr=(H.y>=2020)&(H.y<y); te=H.y==y; H.loc[te,'ppm']=H.loc[te,PREV].values@np.linalg.lstsq(H.loc[tr,PREV].values,H.margin[tr],rcond=None)[0]
M21=V&H.pm.notna(); W=lambda Fs:sc(walk(H,Fs,first=2021,mask=M21)); v=W(['one','vegas']); vm=W(['one','vegas','pm']); mo=W(['one','pm']); vp=W(['one','vegas','ppm']); po=W(['one','ppm']); show('Vegas',v); show('model',mo); show('Vegas+model',vm); show('Vegas+prev-lineup model',vp)
cmpr('adding Vegas to our model',mo,vm); cmpr('adding our model to Vegas',v,vm); cmpr('adding prev-lineup model to Vegas',v,vp)
import scipy.stats as ss
for n,x in(('true',H.pm),('previous',H.ppm)):
    A=np.column_stack([np.ones(q.sum()),H.vegas[q],x[q]]); b,*_=np.linalg.lstsq(A,H.margin[q],rcond=None); e=H.margin[q]-A@b; C=np.linalg.inv(A.T@A)*(e**2).sum()/(len(e)-3); print('margin ~ 1 + vegas + model',n,b.round(3),'se',np.sqrt(np.diag(C)).round(3))
from sklearn.linear_model import LogisticRegression as LR
A=np.column_stack([H.vegas,H.pm]); l=[]
for y in TEST: tr=M21&(H.y<y); c=LR(C=1e6).fit(A[tr],H.win[tr]); l.append((y,c.coef_.round(3)))
pp=pd.Series(np.nan,index=H.index)
for y in TEST: tr=M21&(H.y<y); te=(H.y==y)&V; pp[te]=LR(C=1e6).fit(A[tr],H.win[tr]).predict_proba(A[te])[:,1]
print('logistic check: Vegas+model minus Vegas',fmt(boot(ll(pp,H.win)[q].values-v[0]))); print('corr of the two forecasts',np.corrcoef(H.vegas[q],H.pm[q])[0,1].round(3),'typical gap',(H.vegas-H.pm)[q].abs().mean().round(2))
H.to_parquet('all.parquet')
