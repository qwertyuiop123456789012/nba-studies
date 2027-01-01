"""Numbers added in paper v1.1. Prints to the screen only. Run it after s4_tests.py.
1. Would the three rating settings be the same if 2023-24 had not helped choose them?
2. How long before tip-off were the lines taken?
3. Winners picked in the last row of Table 1, with and without the games whose line was zero.
4. The best log loss if luck were as small as a lost run's rematch check allows, by the method of s10_floor.py."""
import itertools,sys; from concurrent.futures import ProcessPoolExecutor
from common import *; sys.path.insert(0,ROOT+'/pipeline')
# the rating code from backtest.py, stopped before the 2024-25 season, so no later game is read
SRC=open(ROOT+'/pipeline/backtest.py').read(); SRC=SRC[:SRC.index('# Settings the model')].replace('raw=sys.argv[1]',f'raw={RAW!r}').replace('range(2018,2028)','range(2018,2025)')
def miss(setting):
    ns={}; exec(SRC,ns); o,_,_=ns['run'](*setting); r=[]
    for last in(2024,2023):                              # 2024 = 2023-24, as backtest.py does it; 2023 = as the rule says
        q=o[o.y.between(2020,last)&(o.st==2)]; r.append(np.abs(q.margin-np.polyval(np.polyfit(q.rm,q.margin,1),q.rm)).mean())
    return (*setting,*r)
if __name__=='__main__':
    print('--- 1. rating settings'); C=sorted(itertools.product((15,25,45),(3,6,12),(.4,.65)))     # the choices backtest.py allows
    with ProcessPoolExecutor(4) as ex: d=pd.DataFrame(list(ex.map(miss,C)),columns=['half-life','penalty','carryover','with 2023-24','without'])
    for c in('with 2023-24','without'): print(f'best {c}:',d.sort_values(c).iloc[0,:3].tolist(),'average miss',d[c].min().round(4),'next best',d[c].nsmallest(2).iloc[1].round(4))
    H=pd.read_parquet('all.parquet'); q=(H.vegas.notna()&H.y.isin(TEST)).values
    L=pd.read_parquet(RAW+'/lines.parquet').drop_duplicates('game_id'); L=L[L.game_id.astype('int64').isin(H.gid[q])]; m=(pd.to_datetime(L.commence_time)-pd.to_datetime(L.snapshot)).dt.total_seconds()/60
    print('--- 2. minutes before tip-off, the',len(L),'lines used: average',m.mean().round(1),'median',m.median().round(1),'longest',m.max().round(0))
    print('--- 3. winners, true lineup + hindsight')
    for k in('hr_flat','hr_drift'): p=walk(H,STEP['luck']+['dn','tal',k])[1]; w=(p>.5)==(H.win>0); print(k,'all games',w[q].mean().round(4),'line not zero',w[q&(H.vegas!=0)].mean().round(4),'games with a line of zero',int((H.vegas[q]==0).sum()))
    print('--- 4. best log loss by luck, for the three win scales in s10_floor.py'); v=H.vegas[q].values; left=(H.margin-H.vegas)[q].var(); z=np.linspace(-5,5,401); wz=norm.pdf(z); wz/=wz.sum(); ent=lambda p:-(p*np.log(p)+(1-p)*np.log(1-p))
    for sd in(13.29,13.0,12.2):                          # this run's estimate, then the rematch check's middle and low end, typed in from docs/studies-so-far.md
        r=sd**2/left; f=lambda s:.5783+(ent(np.clip(norm.cdf((v[:,None]+s*np.sqrt(1-r)*z)/(s*np.sqrt(r))),1e-12,1-1e-12))*wz).sum(1).mean()-ent(np.clip(norm.cdf(v/s),1e-9,1-1e-9)).mean(); print('luck',sd,[round(float(f(s)),4) for s in(12.02,12.4,13.67)])
