import pandas as pd,numpy as np,ast
L=pd.read_parquet('lines.parquet');L['game_id']=L.game_id.astype(int);L=L.drop_duplicates('game_id')
L['late']=pd.to_datetime(L.snapshot,utc=True)>pd.to_datetime(L.commence_time,utc=True)
print('late lines',L.late.sum(), 'NA', L.home_team_spread.isna().sum())
for y in range(2003,2028):
    s=pd.read_parquet(f'sched_{y}.parquet')
    ls=[c for c in s if 'linescore' in c]
    r=s[(s.season_type==2)]
    x=r[ls[0]].iloc[3] if ls else None
    ty=dict(s.season_type.value_counts())
    msg=''
    if y>=2013:
        g=pd.read_parquet(f'pbp_{y}.parquet',columns=['game_id','season_type','home_team_spread']).groupby('game_id').first();g=g[g.season_type==2]
        m=g.join(L.set_index('game_id').home_team_spread.rename('cl'),how='inner')
        top=g.home_team_spread.abs().value_counts(normalize=True)
        msg=f'mode |sp|={top.index[0]} {top.iloc[0]:.3f} n_lines={len(m)}'
        if len(m): msg+=f' corr {m.corr().loc["home_team_spread","cl"]:.3f} MAD {(m.home_team_spread-m.cl).abs().mean():.2f}'
    print(y,ty,'LS:',repr(x)[:110],msg)
