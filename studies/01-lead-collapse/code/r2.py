import pandas as pd,numpy as np
from channels import load
c=pd.concat([load(y) for y in range(2013,2027)]);c['o']=c.team_score-c.opponent_team_score if 'opponent_team_score' in c else 0
net=c.groupby(['season','team_id']).o.mean()
q=pd.read_parquet('out/channels_loo.parquet').groupby(['season','team_id'])[['oTS','dTS','oTOV','dTOV','oOREB','dOREB']].mean().join(net)
X=np.column_stack([np.ones(len(q)),q.iloc[:,:6]]);k=np.linalg.lstsq(X,q.o,rcond=None)[0];print(len(q),'R2 season net margin on six channels',1-((q.o-X@k)**2).sum()/((q.o-q.o.mean())**2).sum())
