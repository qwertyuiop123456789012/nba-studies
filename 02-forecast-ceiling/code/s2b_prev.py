from common import *
f=pd.read_parquet('feats.parquet'); H=hist().merge(f,on='gid',how='left',suffixes=('','_n')); print('rows lost',H.dn_n.isna().sum())
for a,b in(('dn','dn_n'),('tal','tal_n'),('rx','rx2'),('km','km2')): print(a,'largest gap from history.csv',np.nanmax(abs(H[a]-H[b])).round(4))
g=(H.h_n>0)&(H.a_n>0); print('first-game rows in test',((~g)&H.vegas.notna()&H.y.isin(TEST)).sum())
Y4=(2024,2025,2026,2027); LK=STEP['luck']
def sc(n,X):
    A=LK+['x1','x2']; out=[]
    for how in('refit','live'):
        Z=H.copy(); Z['x1'],Z['x2']=X; T=H.copy(); T['x1'],T['x2']=H.dn,H.tal
        if how=='refit': p=walk(Z,A,years=Y4)[1]
        else:
            p=pd.Series(np.nan,index=H.index)
            for y in Y4: tr=(H.y>=2020)&(H.y<y); te=H.y==y; w=np.linalg.lstsq(T.loc[tr,A].values,H.margin[tr].values,rcond=None)[0]; sd=(H.margin[tr]-T.loc[tr,A]@w).std(); p[te]=norm.cdf(Z.loc[te,A].values@w/sd)
        l=ll(p,H.win); out+= [how,round(l[H.y>=2024].mean(),5),round(l[H.vegas.notna()&H.y.isin(TEST)].mean(),5)]
    print(n,out)
sc('last known list, incl. last season',(H.dnp,H.talp)); sc('first game: use true lineup',(H.dnp.where(g,H.dn),H.talp.where(g,H.tal)))
sc('dnp from prev, first game zero',(H.dnp.where(g,0),H.talp.where(g,0)))
