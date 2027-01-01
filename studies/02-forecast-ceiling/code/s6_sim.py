"""Part 1B. Build games out of possessions and shot types, with both teams' true strength fixed, and see how much margins still bounce around."""
from common import *; import sys; sys.path.insert(0,ROOT+'/pipeline'); import json
P=pd.read_csv('predictions.csv').set_index('gid'); ev=[]; po=[]
for y in TEST:
    d=pd.read_parquet(f'{RAW}/pbp_{y}.parquet',columns=['game_id','season_type','period_number','start_game_seconds_remaining','offense_team_id','possession_number','score_value','scoring_play','home_team_id','team_id','home_score','away_score','is_free_throw','is_field_goal','is_turnover'])
    d=d[(d.season_type==2)&d.possession_number.notna()&d.game_id.isin(P.index)]; d['pts']=np.where(d.scoring_play==True,pd.to_numeric(d.score_value,errors='coerce').fillna(0),0); d['own']=d.pts*(d.team_id==d.offense_team_id); d['i']=np.arange(len(d))
    live=((d.is_free_throw==True)|(d.is_field_goal==True)|(d.is_turnover==True)); d=d[live]
    g=d.groupby(['game_id','possession_number']).agg(q=('period_number','first'),sec=('start_game_seconds_remaining','first'),off=('offense_team_id','first'),home=('home_team_id','first'),pts=('own','sum'),allp=('pts','sum'),hs=('home_score','first'),as_=('away_score','first'),p1=('pts','first')).reset_index(); g['y']=y; po.append(g)
g=pd.concat(po); g['ho']=(g.off==g.home); n=g.game_id.nunique(); g['x']=np.where(g.ho,g.pts,-g.pts); g=g.sort_values(['game_id','possession_number']); 
g['lead']=g.groupby('game_id').x.cumsum()-g.x; g['olead']=np.where(g.ho,g.lead,-g.lead); g['m']=g.game_id.map(P.m_vegas); g['adv']=np.where(g.ho,g.m,-g.m)
fin=g.groupby('game_id').x.sum(); print('games',n,'possessions with a shot, FT or turnover, per game',len(g)/n,'corr with final margin',np.corrcoef(fin,P.margin.reindex(fin.index))[0,1].round(4))
r=g[g.q<=4]; mu,v=r.pts.mean(),r.pts.var(); npos=len(r)/n; print('points per possession',round(mu,3),'variance',round(v,3),'pts dist',r.pts.value_counts(normalize=True).round(3).to_dict())
res=P.margin-P.m_vegas; print('real spread around the Vegas line',res.std().round(2),'regulation-only spread of margin',r.groupby('game_id').x.sum().std().round(2))
sp=r.groupby('game_id').size().std(); print('plain formula: independent possessions, luck SD',np.sqrt(npos*v).round(2))
# how play changes with the score: points per possession after taking out pre-game strength
r=r.assign(e=r.pts-mu,qq=np.where(r.sec<=360,5,r.q)); B=[-60,-20,-15,-10,-5,-.5,.5,5,10,15,20,60]; r['b']=pd.cut(r.olead,B,labels=False); X=np.column_stack([r.adv,r.ho-.5]); b=np.linalg.lstsq(np.column_stack([np.ones(len(r)),X]),r.pts,rcond=None)[0]; r['e']=r.pts-np.column_stack([np.ones(len(r)),X])@b
tab=r.groupby(['qq','b']).e.agg(['mean','size']).unstack(0); print('points per possession above expected by lead of the offense (rows) and quarter (5 = last 6 minutes)'); print(tab['mean'].round(3).to_string()); print('strength slope',b.round(4))
sl=[np.polyfit(np.clip(r.olead[r.qq==q],-25,25),r.e[r.qq==q],1)[0] for q in range(1,6)]; print('slope per point of lead, by part',np.round(sl,5))
# ---- simulate from shot types
Z=pd.concat([pd.read_parquet(f'{RAW}/zones_{y}.parquet') for y in TEST]); Z=Z[Z.game_id.isin(P.index)]; T=pd.concat([pd.read_parquet(f'{RAW}/team_{y}.parquet') for y in TEST]); T=T[T.game_id.astype(int).isin(P.index)]; s=lambda c:pd.to_numeric(T[c]).sum()
zs=['rim','short','mid','c3','ab3']; A=np.array([Z[z+'_a'].sum() for z in zs]); M=np.array([Z[z+'_m'].sum() for z in zs]); share=A/A.sum(); make=M/A; val=np.array([2,2,2,3,3]); fga,fta,tov,orb,fgm=s('field_goals_attempted'),s('free_throws_attempted'),s('turnovers'),s('offensive_rebounds'),s('field_goals_made'); ftp=s('free_throws_made')/fta; and1=.045; ftrips=(fta-and1*fga*1.0)/2; ch=fga+ftrips+tov; pT,pF=tov/ch,ftrips/ch; pO=orb/(fga-fgm+.12*fta*(1-ftp)*0+0); print('shot shares',share.round(3),'makes',make.round(3),'FT%',round(ftp,3),'turnover, trip, off reb',round(pT,3),round(pF,3),round(pO,3))
R=np.random.default_rng(11)
def poss(n,adj):
    """points on n possessions; adj shifts expected points per possession through shot making"""
    pts=np.zeros(n); live=np.ones(n,bool)
    for c in range(6):
        k=np.where(live)[0]
        if not len(k): break
        u=R.random(len(k)); to=u<pT; ft=(u>=pT)&(u<pT+pF); sh=~to&~ft; pts[k[ft]]+=R.binomial(2,ftp,ft.sum()); i=k[sh]; z=R.choice(5,len(i),p=share); sc=np.clip(1+adj[i]/1.15*1.25,.3,1.7); hit=R.random(len(i))<make[z]*sc; pts[i]+=hit*val[z]; f=hit&(R.random(len(i))<and1/.47); pts[i[f]]+=R.random(f.sum())<ftp; live[:]=False; miss=i[~hit]; live[miss[R.random(len(miss))<pO]]=True
    return pts
def game(N,gap,fb,npg,sd):
    """gap = expected margin per game for the home side; fb = slopes of efficiency on the lead by quarter part"""
    per=np.maximum(R.normal(npg/2,sd,N).round().astype(int),70); L=np.zeros(N); a=gap/(npg/2)/2
    for t in range(per.max()):
        on=t<per; fr=t/per; q=np.where(fr>=1-6/48,4,np.minimum((fr*4).astype(int),3)); f=fb[q]*np.clip(L,-25,25); L+=np.where(on,poss(N,a+f)-poss(N,-a-f),0)
    for _ in range(4):
        tie=L==0
        if not tie.any(): break
        for t in range(11): L+=np.where(tie,poss(N,a)-poss(N,-a),0)
    return L
sdp=r.groupby('game_id').size().std()/2*.9; z=np.zeros(5); chk=poss(400000,np.zeros(400000)); print('simulated possession mean, variance',chk.mean().round(3),chk.var().round(3)); N=40000; out={}
for n1,fb in(('independent possessions',z),('teams play to the score',np.array(sl))):
    o=game(N,np.full(N,2.),fb,npos,sdp); out[n1]=o.std(); print(n1,'margin mean',o.mean().round(2),'luck SD',o.std().round(2),'average miss',abs(o-o.mean()).mean().round(2))
gap=np.random.default_rng(5).choice(P.m_vegas.values,N); o=game(N,gap*1.0,np.array(sl),npos,sdp); k=np.polyfit(gap,o,1); print('with Vegas gaps: slope kept',k[0].round(3)); 
if k[0]>0: o=game(N,gap/k[0],np.array(sl),npos,sdp); print('rescaled: miss around the fit',(o-np.polyval(np.polyfit(gap,o,1),gap)).std().round(2),'winner',((o>0)==(gap>0)).mean().round(4),'total SD',o.std().round(2),'real',P.margin.std().round(2))
json.dump(dict(sim=out,slopes=list(sl),npos=npos,mu=mu,var=v),open('sim.json','w'),default=float)
print('--- why real games are tighter than independent possessions: variance of the margin inside each part, against the sum over its possessions')
r['k']=r.x-np.where(r.ho,1,-1)*mu; a=r.groupby(['game_id','q']).agg(x=('x','sum'),n=('x','size'),m=('m','first')).reset_index(); a['e']=a.x-a.m/4
for w in(1,2,3,4): t=a[a.q==w]; print('quarter',w,'real',t.e.var().round(1),'independent',(t.n.mean()*v).round(1),'ratio',(t.e.var()/(t.n.mean()*v)).round(2))
Q=a.pivot(index='game_id',columns='q',values='e').dropna(); print('correlation between quarters\n',Q.corr().round(3).to_string()); print('sum of quarter variances',Q.var().sum().round(1),'variance of the total',Q.sum(axis=1).var().round(1))
x=r.sort_values(['game_id','possession_number']); y1=x.pts-mu; same=x.game_id==x.game_id.shift(1); print('possession and the one just before it (opponent) correlation',np.corrcoef(y1[same],y1.shift(1)[same])[0,1].round(4)); s2=x.game_id==x.game_id.shift(2); print('and own last one',np.corrcoef(y1[s2],y1.shift(2)[s2])[0,1].round(4)); print('home possessions minus away, sd',r.groupby('game_id').ho.agg(lambda z:2*z.sum()-len(z)).std().round(2))
