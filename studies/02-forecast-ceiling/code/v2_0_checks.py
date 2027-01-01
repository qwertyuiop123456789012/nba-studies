"""Numbers added in paper v2.0, after the skeptic's first review. Prints to the screen only.
Run it after s4_tests.py and s5_variance.py.
1. C2 by a second method: wins predicted directly, with a logistic regression. Not planned.
2. The best log loss allowed by the luck estimate's own 95% interval.
3. The learning curve as planned: the bigger model of C3(a), with its 42 inputs and its tuned penalty."""
import json; from common import *; from sklearn.linear_model import LogisticRegression as LR
H=pd.read_parquet('all.parquet'); TRUE=STEP['luck']+['dn','tal']; V=H.vegas.notna(); q=(V&H.y.isin(TEST)).values; f=lambda t:'%.5f (%.5f to %.5f)'%tuple(t)
print('--- 1. what our model adds to Vegas'); H['pm']=np.nan
for y in range(2021,2027): tr=(H.y>=2020)&(H.y<y); te=H.y==y; H.loc[te,'pm']=H.loc[te,TRUE].values@np.linalg.lstsq(H.loc[tr,TRUE].values,H.margin[tr],rcond=None)[0]
M=V&H.pm.notna(); line=lambda F:ll(walk(H,F,first=2021,mask=M)[1],H.win)[q].values       # the planned way, as in s4_tests.py
def direct(F):
    p=pd.Series(np.nan,index=H.index)
    for y in TEST: tr=M&(H.y<y); te=(H.y==y)&V; p[te]=LR(C=1e6,max_iter=5000).fit(H.loc[tr,F].values,H.win[tr]).predict_proba(H.loc[te,F].values)[:,1]
    return ll(p,H.win)[q].values
v,vm,dv,dvm,dm=line(['one','vegas']),line(['one','vegas','pm']),direct(['vegas']),direct(['vegas','pm']),direct(['pm'])
print('planned                       ',f(boot(v-vm))); print('direct, line scored as planned',f(boot(v-dvm))); print('direct on both sides          ',f(boot(dv-dvm))); print('what Vegas adds to our model, direct on both sides',f(boot(dm-dvm)))
print('--- 2. best log loss, by luck'); r=json.load(open('variance.json'))['test 2024-26|drift, tonight lineup']; x=H.vegas[q].values; left=(H.margin-H.vegas)[q].var(); z=np.linspace(-5,5,401); wz=norm.pdf(z); wz/=wz.sum(); ent=lambda p:-(p*np.log(p)+(1-p)*np.log(1-p))
def best(luck,s): k=luck/left; return .5783+(ent(np.clip(norm.cdf((x[:,None]+s*np.sqrt(1-k)*z)/(s*np.sqrt(k))),1e-12,1-1e-12))*wz).sum(1).mean()-ent(np.clip(norm.cdf(x/s),1e-9,1-1e-9)).mean()       # as in s10_floor.py
for n,l in(('low end',r['lo']),('estimate',r['luck']),('high end',r['hi'])): print(f'{n:9s} luck {l**.5:.2f} points, best log loss',[round(float(best(l,s)),4) for s in(12.02,12.4)])
print('--- 3. learning curve, both models on the same random samples'); names='cm rxpace dv l5 l10 net luckw o3 t3 rest g4 g7 trip cont tal10 top1 top3 bench out rm home_split alt_b2b rx_early tal_early'.split()
new=[c for c in H if c in names or c.startswith('c_') or (c.startswith('part') and len(c)==5)]; assert len(new)==42       # the list in s4_tests.py
P=H[H.y.between(2020,2023)&H.tal.notna()]; te=H[q]; g=np.random.default_rng(0)
def once(t,F,lam):
    A=t[F].values; mu,s=A.mean(0),A.std(0)+1e-9; mu[0],s[0]=0,1; Z=(A-mu)/s; w=np.linalg.solve(Z.T@Z+np.diag(np.r_[np.zeros(len(TRUE)),np.full(len(F)-len(TRUE),lam)]),Z.T@t.margin.values); sd=np.sqrt(((t.margin.values-Z@w)**2).sum()/(len(t)-len(TRUE))); return ll(norm.cdf(((te[F].values-mu)/s)@w/sd),te.win.values).mean()
for n in(100,200,400,800,1600,3200,len(P)):
    T=[P.sample(n,random_state=int(g.integers(1e9))) for _ in range(1 if n==len(P) else 60)]; print(n,'eight weights',np.mean([once(t,TRUE,0) for t in T]).round(4),'| with the extras, tuned penalty',np.mean([once(t,TRUE+new,1e6) for t in T]).round(4))
