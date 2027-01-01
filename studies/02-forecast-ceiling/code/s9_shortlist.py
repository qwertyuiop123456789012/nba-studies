"""Exploratory. One idea at a time on top of the live model, on the tuning seasons and on the test games."""
from common import *; H=pd.read_parquet('all.parquet'); TRUE=STEP['luck']+['dn','tal']; e=np.clip(1-np.minimum(H.h_n,H.a_n)/20,0,1); H['tr']=H.h_trade-H.a_trade; H['anytr']=np.maximum(H.h_trade,H.a_trade)
H['tal_tr']=H.tal*H.anytr; H['rx_tr']=H.rx*H.anytr; H['out_v']=H.out
q=(H.vegas.notna()&H.y.isin(TEST)).values; tq=H.y.isin((2022,2023)).values
b=walk(H,TRUE,years=(2022,2023)+TEST); lb=ll(b[1],H.win)
for n,x in(('out-of-it flag',['out_v']),('minutes shared out to 240 (tal10)',['tal10']),('tal10 instead of tal',None),('early season: lean on roster more',['rx_early','tal_early']),('after trades: lean on roster more',['tal_tr','rx_tr']),('old rating too (rm)',['rm']),('channel margin (cm)',['cm']),('star in/out (top1, top3)',['top1','top3']),('last 10',['l10'])):
    F=TRUE+x if x else STEP['luck']+['dn','tal10']; p=walk(H,F,years=(2022,2023)+TEST)[1]; d=ll(p,H.win)-lb; print(f'{n:38s} tuning {np.round(boot(d[tq]),4)}  test {np.round(boot(d[q]),4)}')
D=H[q]; print('out-of-it by season',D.groupby('y').agg(n=('h_out',lambda s:0)).index.tolist(),[(int(((D.h_out!=D.a_out)&(D.y==y)).sum())) for y in TEST])
m=b[0]
for ys in((2021,2022,2023),TEST):
    if 2021 in ys: m=walk(H,TRUE,first=2020,years=(2021,2022,2023))[0]
    else: m=b[0]
    z=(H.out!=0)&H.y.isin(ys)&m.notna(); print('out-of-it side against our forecast',ys,int(z.sum()),np.round(boot(((H.margin-m)*H.out)[z]),2))
# second way for the main numbers: win chance straight from logistic regression, no margin model at all
from sklearn.linear_model import LogisticRegression as LR
def lg(F):
    p=pd.Series(np.nan,index=H.index)
    for y in TEST: tr=(H.y>=2020)&(H.y<y)&(H.vegas.notna() if 'vegas' in F else True); te=(H.y==y)&H[F].notna().all(axis=1); p[te]=LR(C=1e6,max_iter=5000).fit(H.loc[tr,F],H.win[tr]).predict_proba(H.loc[te,F])[:,1]
    return ll(p,H.win)[q].values
S=dict(STEP,prev=STEP['luck']+['dnp','talp'],true=TRUE,hind_true=TRUE+['hr_drift'],vegas=['one','vegas']); L={k:lg([c for c in F if c!='one'] or ['one']) for k,F in S.items()}
print('second way (logistic)',{k:round(v.mean(),4) for k,v in L.items()}); print('  prev->true',np.round(boot(L['true']-L['prev']),4),'true->hindsight',np.round(boot(L['hind_true']-L['true']),4),'true->vegas',np.round(boot(L['vegas']-L['true']),4))
