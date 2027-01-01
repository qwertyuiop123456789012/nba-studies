from common import *
H=hist(); print(H.groupby('y').agg(n=('gid','size'),line=('vegas','count'),first=('date','min'),last=('date','max')))
L=pd.read_parquet(RAW+'/lines.parquet').drop_duplicates('game_id'); mins=(pd.to_datetime(L.commence_time)-pd.to_datetime(L.snapshot)).dt.total_seconds()/60
print(L.columns.tolist()); print('snapshot minutes before tip',mins.describe().round(1).to_dict()); v=H.gid.map(L[mins>=0].set_index('game_id').home_team_spread); print('vegas column equal',np.nanmax(abs(v-H.vegas)),(v.isna()==H.vegas.isna()).all())
LIVE=STEP['luck']+['dn','tal']; m,p=walk(H,LIVE); q=H.vegas.notna()&p.notna()
vp=pd.Series(np.nan,index=H.index)
for y in TEST: tr=(H.y<y)&(H.y>=2020)&H.vegas.notna(); vp[H.y==y]=norm.cdf(H.vegas[H.y==y]/(H.margin-H.vegas)[tr].std())
for n,mm,pp in(('model',m,p),('vegas',H.vegas,vp)): print(n,q.sum(),'ll',ll(pp,H.win)[q].mean().round(4),'mae',(H.margin-mm).abs()[q].mean().round(4),'acc',((pp>.5)==(H.win>0))[q&(H.vegas!=0)].mean().round(4))
