"""As-of team channels: ridge of team-game TS%, TOV%, OREB% (and points) on offense and defense effects."""
import numpy as np,pandas as pd
PEN={'TS':(10,20),'TOV':(20,10),'OREB':(10,20),'PTS':(10,10)}
def load(y):
    d=pd.read_parquet(f'data/tb_{y}.parquet');d=d[(d.season_type==2)&d.team_id.between(1,30)&d.opponent_team_id.between(1,30)].drop_duplicates(['game_id','team_id']).copy()
    n={k:pd.to_numeric(d[k]).astype(float) for k in['field_goals_attempted','free_throws_attempted','offensive_rebounds','defensive_rebounds','turnovers','team_score']}
    d['tsa']=n['field_goals_attempted']+.44*n['free_throws_attempted'];d['tov']=n['turnovers'];d['orb']=n['offensive_rebounds'];d['drb']=n['defensive_rebounds'];d['pts']=n['team_score']
    o=d[['game_id','team_id','drb']].rename(columns={'team_id':'opponent_team_id','drb':'odrb'});d=d.merge(o,on=['game_id','opponent_team_id'])
    d['TS']=d.pts/(2*d.tsa);d['wTS']=d.tsa;d['TOV']=d.tov/(d.tsa+d.tov);d['wTOV']=d.tsa+d.tov
    d['OREB']=d.orb/(d.orb+d.odrb);d['wOREB']=d.orb+d.odrb;d['PTS']=d.pts;d['wPTS']=1.
    d['day']=pd.to_datetime(d.game_date).dt.normalize()
    return d.sort_values(['day','game_id','team_id']).reset_index(drop=True)
def solve(Gm,b,sw,n,pen):
    c=n/sw;P=np.diag([0.]+[pen[0]]*30+[pen[1]]*30);return np.linalg.solve(Gm*c+P,b*c)
def season(y,mode='asof',minday=0):
    d=load(y);n=len(d);X=np.zeros((n,61));X[:,0]=1;X[np.arange(n),d.team_id.astype(int)]=1;X[np.arange(n),30+d.opponent_team_id.astype(int)]=1
    day=pd.factorize(d.day)[0];out=[]
    parts={}
    for ch in PEN:
        w=d['w'+ch].to_numpy();v=d[ch].to_numpy();XW=X*w[:,None]
        parts[ch]=[(XW[day==k].T@X[day==k],XW[day==k].T@v[day==k],w[day==k].sum(),(day==k).sum()) for k in range(day.max()+1)]
    tot={ch:[sum(p[i] for p in parts[ch]) for i in range(4)] for ch in PEN};run={ch:[np.zeros((61,61)),np.zeros(61),0.,0] for ch in PEN}
    cnt=np.zeros(31)
    for k in range(day.max()+1):
        rows=d[day==k];r=pd.DataFrame({'game_id':rows.game_id.to_numpy(),'team_id':rows.team_id.to_numpy(int),'gp':cnt[rows.team_id.to_numpy(int)]})
        t=r.team_id.to_numpy()
        for ch in PEN:
            q=run[ch] if mode=='asof' else [tot[ch][i]-parts[ch][k][i] for i in range(4)]
            if q[3]>0:
                z=solve(q[0],q[1],q[2],q[3],PEN[ch]);r['mu'+ch]=z[0];r['o'+ch]=z[t];r['d'+ch]=z[30+t]
            else: r['mu'+ch]=r['o'+ch]=r['d'+ch]=np.nan
            run[ch]=[run[ch][i]+parts[ch][k][i] for i in range(4)]
        np.add.at(cnt,t,1);out.append(r)
    r=pd.concat(out);r['season']=y;return r
if __name__=='__main__':
    for m in('asof','loo'):
        c=pd.concat([season(y,m) for y in range(2013,2027)],ignore_index=True);c.to_parquet(f'out/channels_{m}.parquet');print(m,len(c),c.isna().any(axis=1).sum())
    c=pd.read_parquet('out/channels_loo.parquet').groupby(['season','team_id'])[['oTS','dTS','oTOV','dTOV','oOREB','dOREB']].mean()
    print(c.std().round(4).to_dict());print(c.xs(2026,level=0).sort_values('oTS').tail(3).round(3))
    # leak check: changing a late game must not move earlier as-of values
    import copy
    a=season(2023);orig=load
    def L2(y):
        d=orig(y);i=d.index[d.day==d.day.unique()[100]][0];d.loc[i,['TS','OREB','TOV']]=[.9,.9,.5];return d
    globals()['load']=L2;b=season(2023);ch=(a[['oTS','dTS','oOREB','oTOV']].fillna(0)-b[['oTS','dTS','oOREB','oTOV']].fillna(0)).abs().max(axis=1).to_numpy()
    print('first changed row',np.flatnonzero(ch>1e-12)[0],'of',len(a),'; rows through day 100:',(pd.factorize(orig(2023).day)[0]<=100).sum())
