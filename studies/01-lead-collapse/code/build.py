"""One row per game: lead at each checkpoint, final margin, spread, Elo."""
import pandas as pd, numpy as np
CP={'half':(2,0),'midq3':(3,360),'endq3':(3,0)}      # (period, seconds left)
rows=[];log=[];S=[]
for y in range(2003,2027):                            # 2027 (this season) deliberately not read
    s=pd.read_parquet(f'data/sched_{y}.parquet')
    s=s[s.status_type_completed.astype(bool)].copy()
    for c in ['game_id','home_id','away_id','home_score','away_score']: s[c]=pd.to_numeric(s[c],errors='coerce')
    s=s[s.home_id.between(1,30)&s.away_id.between(1,30)&s.season_type.isin([2,3,5])]
    s=s.drop_duplicates('game_id')
    s['when']=pd.to_datetime(s['date'],utc=True)
    S.append(s[['game_id','season','season_type','when','home_id','away_id','home_score','away_score','neutral_site']+(['home_linescores','away_linescores'] if 'home_linescores' in s else [])])
    cols=['game_id','period_number','clock_minutes','clock_seconds','home_score','away_score','order_index','home_team_id']
    if y>=2013: cols+=['home_team_spread']
    d=pd.read_parquet(f'data/pbp_{y}.parquet',columns=cols)
    d['game_id']=d.game_id.astype('int64')
    d=d[d.game_id.isin(s.game_id)].sort_values(['game_id','order_index'])
    d['left']=d.clock_minutes*60+d.clock_seconds
    d['m']=d.home_score-d.away_score
    g=d.groupby('game_id')
    r=pd.DataFrame({'periods':g.period_number.max(),'pbp_h':g.home_score.max(),'pbp_a':g.away_score.max(),'home_pbp':g.home_team_id.first()})
    r['spread']=g.home_team_spread.first() if y>=2013 else np.nan
    for k,(p,t) in {**CP,'reg':(4,0)}.items():
        q=d[(d.period_number<p)|((d.period_number==p)&(d.left>=t))].groupby('game_id')
        r[k]=q.m.last(); r[k+'_h']=q.home_score.last(); r[k+'_a']=q.away_score.last()
    # every regulation period must be present
    r['np']=d[d.period_number<=4].groupby('game_id').period_number.nunique()
    rows.append(r)
G=pd.concat(S,ignore_index=True).merge(pd.concat(rows).reset_index(),on='game_id',how='left').sort_values(['when','game_id']).reset_index(drop=True)
G['final']=G.home_score-G.away_score
# bubble = neutral floor
G['neutral']=G.neutral_site.astype(bool)|((G.season==2020)&(G.when>='2020-07-01'))
# Elo, earlier games only
R={};cur=None;eh=[]
for x in G.itertuples():
    if x.season!=cur:
        R={k:.75*v+.25*1505 for k,v in R.items()};cur=x.season
    a,b=R.get(x.home_id,1500.),R.get(x.away_id,1500.)
    dif=a-b+(0 if x.neutral else 100); eh.append(dif)
    p=1/(1+10**(-dif/400)); w=x.final>0
    wd=dif if w else -dif
    k=20*(abs(x.final)+3)**.8/(7.5+.006*wd)
    ch=k*(w-p); R[x.home_id]=a+ch;R[x.away_id]=b-ch
G['elo']=np.array(eh)/28.                             # Elo points to scoreboard points, usual /28
G['has_pbp']=G.periods.notna()
G['ok_periods']=G.np==4
G['ok_final']=(G.pbp_h==G.home_score)&(G.pbp_a==G.away_score)&(G.home_pbp==G.home_id)
G['ok']=G.has_pbp&G.ok_periods&G.ok_final
import re
def ls(v,n):                                          # quarter scores are stored as text
    z=[float(i) for i in re.findall(r"'value': ([\d.]+)",str(v))][:n]
    return sum(z) if len(z)==n else np.nan
for k,n in (('half',2),('endq3',3)):
    G['ls_'+k]=G.home_linescores.map(lambda v:ls(v,n))-G.away_linescores.map(lambda v:ls(v,n))
G.drop(columns=['home_linescores','away_linescores']).to_parquet('out/games.parquet')
print('completed games',len(G))
t=G.groupby('season').agg(games=('ok','size'),no_pbp=('has_pbp',lambda v:(~v).sum()),missing_period=('ok_periods',lambda v:(~v).sum()),ok=('ok','sum'),spread=('spread',lambda v:v.notna().sum()));print(t.to_string())
o=G[G.ok]
for k in('half','endq3'):
    z=o[o['ls_'+k].notna()]; e=(z[k]!=z['ls_'+k]);print(k,'checked',len(z),'disagree',e.sum(),'mean abs when off',(z[k]-z['ls_'+k]).abs()[e].mean())
print('reg tie iff OT mismatches',((o.reg==0)!=(o.periods>4)).sum(), 'reg!=final w/o OT',((o.reg!=o.final)&(o.periods==4)).sum())
print('neutral ids', o.season_type.value_counts().to_dict())

for k in('half','endq3'):
    z=o[o['ls_'+k].notna()&(o[k]!=o['ls_'+k])];print(z[['game_id','season','season_type',k,'ls_'+k,'final']].head(12).to_string())
print(o[((o.reg==0)!=(o.periods>4))][['game_id','season','reg','periods','final']].to_string())
print(o[['half','midq3','endq3']].isna().sum().to_dict())
