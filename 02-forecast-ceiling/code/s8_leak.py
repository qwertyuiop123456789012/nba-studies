"""Rewrite one midseason game completely, rebuild every input from raw data, and compare with the original."""
import subprocess,os,sys,io; from common import *; sys.path.insert(0,ROOT+'/pipeline'); G0=401705130
src=open(ROOT+'/pipeline/backtest.py').read(); src=src[:src.index('# Settings the model')].replace("raw=sys.argv[1]","raw=RAWX").replace('range(2018,2028)','range(2018,2027)')
def base(raw): ns={'RAWX':raw}; exec(src,ns); o,_,_=ns['run'](25,12,.4,True); return o.set_index('gid')[['rm','elo','b2b','dv','rt','ds']]
T=pd.read_parquet(RAW+'/team_2025.parquet'); T=T[(T.season_type==2)]; dd=pd.to_datetime(T.game_date); G0=int(T[(dd=='2025-01-15')].game_id.iloc[0]); D0=pd.Timestamp('2025-01-15'); print('rewriting game',G0,T[T.game_id==G0][['team_abbreviation','team_score']].values.tolist())
X=ROOT+'/leak'
for f in os.listdir(RAW):
    if f.endswith('.parquet') and not os.path.exists(f'{X}/{f}') and f not in('team_2025.parquet','player_2025.parquet','pbp_2025.parquet','zones_2025.parquet','stints_2025.parquet'): os.symlink(f'{RAW}/{f}',f'{X}/{f}')
t=pd.read_parquet(RAW+'/team_2025.parquet'); k=t.game_id==G0; a=k&(t.team_home_away=='home'); b=k&(t.team_home_away!='home'); num=lambda c:pd.to_numeric(t[c])
for c,s in(('team_score',60),('field_goals_made',20),('three_point_field_goals_made',15),('field_goals_attempted',10)): t[c]=num(c).astype(float); t.loc[a,c]+=s; t.loc[b,c]-=0
t['opponent_team_score']=num('opponent_team_score').astype(float); t.loc[b,'opponent_team_score']+=60; t.to_parquet(X+'/team_2025.parquet')
p=pd.read_parquet(RAW+'/player_2025.parquet'); k=p.game_id==G0
for c in('points','minutes','field_goals_made','assists'): p[c]=pd.to_numeric(p[c],errors='coerce').astype(float); p.loc[k,c]=p.loc[k,c].values[::-1]*2
p.to_parquet(X+'/player_2025.parquet')
d=pd.read_parquet(RAW+'/pbp_2025.parquet'); k=(d.game_id==G0)&(d.is_field_goal==True); d.loc[k,'is_made_shot']=~d.loc[k,'is_made_shot'].astype(bool); d.loc[k,'scoring_play']=d.loc[k,'is_made_shot']; d.loc[k,'score_value']=np.where(d.loc[k,'is_made_shot'],3,0).astype('int32'); d.loc[k,['coordinate_x','coordinate_y']]=0.; d.to_parquet(X+'/pbp_2025.parquet')
r=lambda *c:subprocess.run([sys.executable,*c],check=True,cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
import shutil; shutil.copytree(ROOT+'/pipeline',X+'/pipeline',dirs_exist_ok=True)
import importlib.util; z=importlib.util.spec_from_file_location('z',ROOT+'/pipeline/zones.py'); zz=importlib.util.module_from_spec(z); z.loader.exec_module(zz); zz.build(X+'/pbp_2025.parquet').to_parquet(X+'/zones_2025.parquet')
r(X+'/pipeline/impact.py',X,'--history','--no-download'); r(ROOT+'/s1_features.py',X,X+'/feats.parquet')
o1,o2=base(RAW),base(X); f1,f2=[pd.read_parquet(q).set_index('gid') for q in(ROOT+'/feats.parquet',X+'/feats.parquet')]
H=hist().set_index('gid'); j=o1.join(H[['rm','elo','b2b','dv']],rsuffix='_h',how='inner'); print('rating rebuild equals history.csv, largest gap',{c:round(float((j[c]-j[c+'_h']).abs().max()),4) for c in('rm','elo','b2b','dv')})
for nm,A,B,dt in(('ratings',o1,o2,H.date),('features',f1.drop(columns=['date','y']),f2.drop(columns=['date','y']),f1.date)):
    B=B.reindex(A.index); g=(A.fillna(0)-B.fillna(0)).abs(); dt=dt.reindex(A.index); e=g[dt<=D0]; l=g[(dt>D0)&(dt<=D0+pd.Timedelta(days=60))]; print(nm,'games up to that day',len(e),'largest change',e.max().max(),'| columns that moved',e.max()[e.max()>1e-9].round(5).to_dict(),'| later games, largest change',round(float(l.max().max()),2))
    if nm=='features': print('   later change in the live inputs',l[['rx2','dn','tal','dnp','talp']].max().round(2).to_dict())
