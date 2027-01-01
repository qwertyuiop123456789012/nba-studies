"""How much does it matter that the player ratings use whole-season league averages, later games included?
Rebuilds the ratings with the season before's averages, in a separate folder (lgavg/), and scores both versions. Run it after s1_features.py."""
import shutil,subprocess,sys; from common import *; X=ROOT+'/lgavg'
os.makedirs(X+'/raw',exist_ok=True); [shutil.copytree(f'{ROOT}/{d}',f'{X}/{d}',dirs_exist_ok=True) for d in('pipeline','data')]; [shutil.copy(f'{ROOT}/{n}',X) for n in('common.py','s1_features.py')]
for n in os.listdir(RAW):
    if n.endswith('.parquet') and not os.path.exists(f'{X}/raw/{n}'): os.symlink(f'{RAW}/{n}',f'{X}/raw/{n}')
p=X+'/pipeline/impact.py'; t=open(p).read(); old='L={k:S.y.map({y:v[k] for y,v in lg.items()}).values'; assert t.count(old)==1
open(p,'w').write(t.replace(old,'L={k:S.y.map({y:lg.get(y-1,v)[k] for y,v in lg.items()}).values'))       # the first season has none before it, so it keeps its own
for c in(['pipeline/impact.py','raw','--history','--no-download'],['s1_features.py','raw','feats.parquet']): subprocess.run([sys.executable,*c],cwd=X,check=True,stdout=subprocess.DEVNULL)
def score(path):
    c=['dn','tal','dnp','talp']; F=pd.read_parquet(path)[['gid']+c].drop_duplicates('gid'); H=hist().drop(columns=['dn','tal']).merge(F,on='gid',how='left'); q=(H.vegas.notna()&H.y.isin(TEST)).values; K=STEP['luck']
    return H,q,ll(walk(H,K+['dn','tal'])[1],H.win).values,ll(walk(H,K+['dnp','talp'])[1],H.win).values
A,q,ta,pa=score(ROOT+'/feats.parquet'); B,_,tb,pb=score(X+'/feats.parquet'); assert (A.gid==B.gid).all()
for c in('dn','tal'): d=(A[c]-B[c]).abs()[A.y>=2020]; print(c,'largest change',d.max().round(3),'average',d.mean().round(4),'usual size',A[c].abs().mean().round(2))
print('games',q.sum(),'| true lineup, whole-season averages %.5f, season before %.5f'%(ta[q].mean(),tb[q].mean()),'| difference %.6f (%.6f to %.6f)'%boot((tb-ta)[q])); print('value of who plays: before %.4f (%.4f to %.4f)'%boot((pa-ta)[q]),'after %.4f (%.4f to %.4f)'%boot((pb-tb)[q]))
