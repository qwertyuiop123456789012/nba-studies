from common import *
import json
H=hist().merge(pd.read_parquet(ROOT+'/feats.parquet')[['gid','dnp','talp','h_n','a_n']],on='gid',how='left'); LK=STEP['luck']
runs={k:walk(H,F) for k,F in STEP.items()}
runs['prev']=walk(H,LK+['dnp','talp']); runs['true']=walk(H,LK+['dn','tal'])
# previous lineup put through the weights learned on true lineups (how the live model would behave)
m=pd.Series(np.nan,index=H.index); p=m.copy(); vp=m.copy()
for y in TEST:
    tr=(H.y>=2020)&(H.y<y); te=H.y==y; F=LK+['dn','tal']; w=np.linalg.lstsq(H.loc[tr,F].values,H.margin[tr].values,rcond=None)[0]; sd=(H.margin[tr]-H.loc[tr,F]@w).std(); m[te]=H.loc[te,LK+['dnp','talp']].values@w; p[te]=norm.cdf(m[te]/sd)
    t2=tr&H.vegas.notna(); vp[te]=norm.cdf(H.vegas[te]/(H.margin-H.vegas)[t2].std())
runs['prev_livew']=(m,p); runs['vegas']=(H.vegas,vp)
q=(H.vegas.notna()&H.y.isin(TEST)).values; L={}; E={}; rows=[]
for k,(mm,pp) in runs.items():
    L[k]=ll(pp,H.win)[q].values; E[k]=(H.margin-mm).abs()[q].values; rows.append(dict(step=k,n=q.sum(),ll=L[k].mean(),acc=(((pp>.5)==(H.win>0))[q&(H.vegas!=0)]).mean(),mae=E[k].mean(),brier=((pp-H.win)**2)[q].mean()))
R=pd.DataFrame(rows).set_index('step'); print(R.round(4)); dates=H.date[q].values
cmpr=[]
for a,b in (('home','elo'),('elo','ratings'),('ratings','luck'),('luck','prev'),('prev','true'),('true','vegas'),('prev','vegas'),('luck','true'),('luck','vegas'),('prev_livew','true'),('home','vegas')):
    d=boot(L[b]-L[a]); dd=bootdate(L[b]-L[a],dates); e=boot(E[b]-E[a]); cmpr.append(dict(frm=a,to=b,dll=d[0],lo=d[1],hi=d[2],dlo=dd[0],dhi=dd[1],dmae=e[0],mlo=e[1],mhi=e[2]))
C=pd.DataFrame(cmpr); print(C.round(4).to_string())
allq=(H.y>=2024).values; mp=walk(H,LK+['dnp','talp'],years=(2024,2025,2026,2027))[1]; print('previous lineup, all 4146',ll(mp,H.win)[allq].mean())
for y in TEST: print(y,{k:round(L[k][(H.y[q]==y).values].mean(),4) for k in L})
R.to_csv('ladder.csv'); C.to_csv('ladder_steps.csv',index=False); S=H.loc[q,['gid','y','date','home','away','margin','vegas']].copy()
for k,(mm,pp) in runs.items(): S['m_'+k]=mm[q]; S['p_'+k]=pp[q]
S.to_csv('predictions.csv',index=False)
