import pandas as pd,numpy as np
for y in range(2003,2028):
    d=pd.read_parquet(f'pbp_{y}.parquet',columns=['game_id','season_type','period_number','clock_minutes','clock_seconds','home_score','away_score','order_index','game_spread_available','home_team_spread','score_source','home_team_id','away_team_id'])
    s=pd.read_parquet(f'sched_{y}.parquet')
    g=d.groupby('game_id').agg(st=('season_type','first'),sp=('home_team_spread','first'),av=('game_spread_available','first'),mp=('period_number','max'))
    sr=s[(s.season_type==2)&s.status_type_completed.astype(bool)]
    print(y,'sched reg',len(sr),'pbp reg',(g.st==2).sum(),'matched',sr.game_id.astype(int).isin(g.index.astype(int)).sum(),'spreadavail %.2f'%g.av.astype(float).mean(),'nuniq',g.sp.nunique(),'clockNA %.4f'%d.clock_minutes.isna().mean(),d.score_source.value_counts(dropna=False).to_dict(),'neutral',int(sr.neutral_site.astype(bool).sum()))
s=pd.read_parquet('sched_2010.parquet');print(s[['home_linescores','home_score','home_id','game_date']].iloc[0].to_dict())
s=pd.read_parquet('sched_2026.parquet');print(s[['home_linescores','home_score','home_id','game_date']].iloc[0].to_dict());print(s.season_type.value_counts().to_dict())
