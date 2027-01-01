from common import *
H=pd.read_parquet('all.parquet'); LK=STEP['luck']; TRUE=LK+['dn','tal']; PREV=LK+['dnp','talp']; q=(H.vegas.notna()&H.y.isin(TEST)).values
rt,rp=walk(H,TRUE),walk(H,PREV); vp=pd.Series(np.nan,index=H.index)
for y in TEST: tr=(H.y<y)&(H.y>=2020)&H.vegas.notna(); vp[H.y==y]=norm.cdf(H.vegas[H.y==y]/(H.margin-H.vegas)[tr].std())
D=H[q].copy(); D['ltr'],D['lp'],D['lv']=ll(rt[1],H.win)[q],ll(rp[1],H.win)[q],ll(vp,H.win)[q]; D['mt']=rt[0][q]; D['mp']=rp[0][q]; D['g']=D.ltr-D.lv; D['gp']=D.lp-D.lv; D['e']=(D.margin-D.mt).abs()-(D.margin-D.vegas).abs()
n1,n2=D.h_n,D.a_n
S={'early (either under 15 games)':(n1<15)|(n2<15),'after trades':(D.h_trade>0)|(D.a_trade>0),'star returns':(D.h_star>0)|(D.a_star>0),'late, out of it':(D.h_out>0)|(D.a_out>0)}
def diff(x,s,n=10000):
    a,b=x[s].values,x[~s].values; g=np.random.default_rng(3); da=np.concatenate([a[g.integers(0,len(a),(500,len(a)))].mean(1)-b[g.integers(0,len(b),(500,len(b)))].mean(1) for _ in range(n//500)]); return a.mean()-b.mean(),*np.percentile(da,(2.5,97.5,.625,99.375))
print('whole set gap to Vegas',D.g.mean().round(4)); rows=[]
for k,s in S.items():
    a=boot(D.g[s]); d=diff(D.g,s); dp=diff(D.gp,s); rows.append(dict(situation=k,n=int(s.sum()),gap_in=a[0],lo=a[1],hi=a[2],gap_out=D.g[~s].mean(),diff=d[0],dlo=d[1],dhi=d[2],d98lo=d[3],d98hi=d[4],prev_gap=D.gp[s].mean(),prev_diff=dp[0],plo=dp[1],phi=dp[2],disagree=(D.mt-D.vegas).abs()[s].mean()))
s=~np.logical_or.reduce(list(S.values())); a=boot(D.g[s]); rows.append(dict(situation='none of these',n=int(s.sum()),gap_in=a[0],lo=a[1],hi=a[2],prev_gap=D.gp[s].mean(),disagree=(D.mt-D.vegas).abs()[s].mean()))
W=pd.DataFrame(rows); W.to_csv('vegas_splits.csv',index=False); print(W.round(4).to_string())
print('share of the total gap that comes from each situation',{k:round(D.g[s].sum()/D.g.sum(),2) for k,s in S.items()})
# in which direction are we wrong? out-of-it teams: do they do worse than we say, and does Vegas know?
o=(D.h_out-D.a_out); z=o!=0; print('out-of-it side beats our forecast by',boot(((D.margin-D.mt)*o)[z]),'beats Vegas by',boot(((D.margin-D.vegas)*o)[z]),z.sum())
st=(D.h_star-D.a_star); z=st!=0; print('star-return side vs us',np.round(boot(((D.margin-D.mt)*st)[z]),2),'vs Vegas',np.round(boot(((D.margin-D.vegas)*st)[z]),2),z.sum())
print('--- exploratory: gap by month'); print(D.groupby(D.date.dt.month).agg(n=('g','size'),gap=('g','mean'),gap_prev=('gp','mean')).loc[[10,11,12,1,2,3,4]].round(4).to_string())
print('--- exploratory: gap by how much the lineup changed'); D['ch']=pd.qcut((D.dn-D.dnp).abs()+(D.tal-D.talp).abs(),4,labels=False); print(D.groupby('ch').agg(n=('g','size'),true=('g','mean'),prev=('gp','mean')).round(4).to_string())
print('=== part 5: training size'); rng=np.random.default_rng(0); new=[c for c in open('newcols.txt').read().split()] if __import__('os').path.exists('newcols.txt') else []
P=H[(H.y.between(2020,2023))&H.tal.notna()]; te=H[q]; out=[]
def once(tr,F,lam):
    A=tr[F].values; mu,s=A.mean(0),A.std(0)+1e-9; mu[0],s[0]=0,1; Z=(A-mu)/s; pen=np.r_[np.zeros(len(TRUE)),np.full(len(F)-len(TRUE),lam)]; w=np.linalg.solve(Z.T@Z+np.diag(pen),Z.T@tr.margin.values); sd=np.sqrt(((tr.margin.values-Z@w)**2).sum()/max(len(tr)-len(TRUE),1)); return ll(norm.cdf(((te[F].values-mu)/s)@w/sd),te.win.values).mean()
extra=[c for c in H if c in ('cm','rxpace','dv','l5','l10','net','luckw','o3','t3','rest','g4','g7','trip','cont','tal10','top1','top3','bench','out','home_split','rx_early','tal_early') or c.startswith('c_') or (c.startswith('part') and len(c)==5)]
for n in(100,200,400,800,1600,3200,len(P)):
    k=1 if n==len(P) else 150; a=[once(P.sample(n,random_state=int(rng.integers(1e9))),TRUE,0) for _ in range(k)]; b=[once(P.sample(n,random_state=int(rng.integers(1e9))),TRUE+extra,300) for _ in range(min(k,60))]; out.append((n,np.mean(a),np.mean(b))); print(n,'8 weights',np.mean(a).round(4),'+',len(extra),'extras',np.mean(b).round(4))
c=pd.DataFrame(out,columns=['n','small','big']); c.to_csv('learning_curve.csv',index=False)
for k in('small','big'): f=np.polyfit(1/c.n[2:],c[k][2:],1); print(k,'score with endless games, by a straight line in 1/n',f[1].round(4),'at',len(P),round(np.polyval(f,1/len(P)),4))
print('--- games into the season: average miss and log loss of steps 4 and 6 (exploratory)'); m4=walk(H,LK); D['l4']=ll(m4[1],H.win)[q]; D['nn']=pd.cut(np.minimum(n1,n2),[-1,9,19,29,49,82]); print(D.groupby('nn',observed=True).agg(n=('g','size'),step4=('l4','mean'),step6=('ltr','mean'),vegas=('lv','mean')).round(4).to_string())
