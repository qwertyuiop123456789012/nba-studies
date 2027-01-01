from common import *
a,b=[pd.read_parquet(q).set_index('gid') for q in(ROOT+'/feats.parquet',ROOT+'/leak/feats.parquet')]; G0=401705127; D0=pd.Timestamp('2025-01-15'); dt=a.date; g=(a.drop(columns=['date','y']).fillna(0)-b.drop(columns=['date','y']).reindex(a.index).fillna(0)).abs()
e=g[(dt<=D0)&(g.index!=G0)]; l=g[dt>D0]; LIVE=['rx2','dn','tal','dnp','talp','b2b_' if 'b2b_' in g else 'km2']
print('other games up to that day',len(e),'largest change, live inputs',{c:float('%.1g'%e[c].max()) for c in LIVE},'| all columns',e.max().max().round(5),e.max().nlargest(4).round(5).to_dict())
f1,f2=a.reindex(e.index),b.reindex(e.index); H=hist().set_index('gid'); w=dict(rx2=.734,dn=.366,tal=.428); print('largest change in an earlier forecast margin, points',sum(w[c]*(f1[c]-f2[c]) for c in w).abs().max().round(6)); print('later games, live inputs moved by up to',l[LIVE].max().round(2).to_dict())
y=dt.dt.year; s25=(a.y==2025); print('same season earlier games',e[s25.reindex(e.index)][LIVE].max().to_dict())
