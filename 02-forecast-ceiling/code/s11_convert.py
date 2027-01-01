"""Why the plain bell-curve conversion is too gloomy, and a version tied to how margins really turn into wins."""
from common import *; from scipy.optimize import minimize_scalar; from scipy.stats import kurtosis
H=pd.read_parquet('all.parquet'); V=H[H.vegas.notna()&H.y.between(2021,2026)]
for nm,d in(('2021-23',V[V.y<=2023]),('2024-26',V[V.y>=2024]),*[(str(y),V[V.y==y]) for y in range(2021,2027)]):
    e=d.margin-d.vegas; f=lambda s:ll(norm.cdf(d.vegas/s),d.win).mean(); s=minimize_scalar(f,bounds=(6,25),method='bounded').x; big=d.vegas.abs()>=8; g=np.random.default_rng(0); bs=[]
    if len(d)>2000:
        for _ in range(300): i=g.integers(0,len(d),len(d)); vv,ww=d.vegas.values[i],d.win.values[i]; bs.append(minimize_scalar(lambda s:ll(norm.cdf(vv/s),ww).mean(),bounds=(6,25),method='bounded').x)
    print(nm,'margin spread round line',e.std().round(2),'win-scale spread',round(s,2),np.percentile(bs,(2.5,97.5)).round(2) if bs else '','slope of margin on line',np.polyfit(d.vegas,d.margin,1)[0].round(3),'sd of line',d.vegas.std().round(2),'extra kurtosis',round(kurtosis(e),2),'spread big favs',e[big].std().round(2),'close games',e[~big].std().round(2),'said',f'{(np.maximum(norm.cdf(d.vegas/e.std()),1-norm.cdf(d.vegas/e.std()))).mean():.4f}','won',f'{((d.vegas>0)==(d.margin>0))[d.vegas!=0].mean():.4f}')
