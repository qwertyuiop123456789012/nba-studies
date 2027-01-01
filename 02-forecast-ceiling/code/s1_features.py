"""Every pre-game input the study needs, each from earlier games only (except the true-lineup ones, which know who was active).
python3 s1_features.py RAWDIR OUT.parquet"""
import sys,os,pickle,json,itertools; import numpy as np,pandas as pd
ROOT=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,ROOT+'/pipeline'); import core,matchup as mu
raw,outf=sys.argv[1],sys.argv[2]; Mo=json.load(open(ROOT+'/pipeline/model.json')); hl,lam,carry=Mo['hl'],Mo['lam'],Mo['carry']
pid,snap=pickle.load(open(raw+'/snapshots.pkl','rb')); PL=core.Players(); ALL=lambda p:p; rows=[]
WEST={'DAL','DEN','GS','HOU','LAC','LAL','MEM','MIN','NO','OKC','PHX','POR','SA','SAC','UTAH'}
pri={c:None for c in mu.CH}; P0=None; mu0=106.; lg=[.355,1.03]; R={i:1500. for i in range(1,31)}; lastlist={}
def talent(I,M,k): o=np.argsort(-M)[:k]; return float((I[o]*M[o]).sum()/max(M[o].sum(),1e-6)*5)
for y in range(2018,2028):
    T,P=core.load(raw,y); PL.av={}; PL.n={}; pg={g:x for g,x in P.groupby('gid')}; chf=None
    if y>=2019:
        Z=pd.read_parquet(f'{raw}/zones_{y}.parquet'); Z=Z.assign(npts=np.nan,npos=np.nan) if y==2019 else Z
        T=mu.attach(T,Z); pts,lg=mu.clean(T,lg); T['cp']=pts; F={}
        for c in mu.CH: pri[c],F[c]=mu.channel(T,c,pri[c],walk=True)
        dt=mu.days(T); G=np.column_stack([dt,T.tid,T.opp,T.home,pts]).astype(float); Mc=core.Points(P0)
        G2=G.copy(); G2[:,4]=T.pts
    ab=T.drop_duplicates('tid').set_index('tid').abbr.to_dict(); conf={t:ab[t] in WEST for t in ab}; ix={(g,t):i for i,(g,t) in enumerate(zip(T.gid,T.tid))}; W={t:0 for t in ab}; N=dict(W); hist={t:[] for t in ab}; pteam={}; missed={}; SEASON={2020:72,2021:72}.get(y,82); spot=8 if y<=2020 else 10; where={}; ptg={}; since={}
    for d,g in T[T.home==1].groupby('date'):
        od=d.toordinal(); z=snap.get(d.year*24+(d.month-1)*2+(d.day>15)); 
        if y>=2019: Mc.fit(G[G[:,0]<od],od,mu0,hl,lam,carry)
        if z: parts=np.hstack([z[0],z[1]]); imp=dict(zip(pid.tolist(),parts.sum(1).tolist())); pi={p:i for i,p in enumerate(pid.tolist())}
        upd=[]
        for r in g.itertuples():
            x=pg.get(r.gid)
            if x is None: continue
            rec=dict(y=y,gid=r.gid,date=d,st=r.stype,h=r.tid,a=r.opp); S=[]
            for t in (r.tid,r.opp):
                q=x[x.tid==t]; ok=dict(zip(q.pid,q.ok)); s={}; av=PL.av.get(t,{}); have={p for p,k in ok.items() if k}
                prev=lastlist.get(t,set())
                if z:
                    s['dn'],s['tal']=core.roster(PL,t,lambda p:ok.get(p,False),imp,have); s['dnp'],s['talp']=core.roster(PL,t,lambda p:p in prev,imp,prev)
                    # other ways to describe tonight's roster (true lineup)
                    K=[p for p in have if PL.v.get(p) and PL.v[p][0]>0 and p in pi]
                    if K:
                        I=np.array([imp[p] for p in K]); M=np.array([PL.v[p][1]/(PL.v[p][0]+2)/48 for p in K]); o=np.argsort(-M)[:10]; w=np.minimum(M[o]*5/max(M[o].sum(),1e-6),.8); s['tal10']=float((I[o]*w).sum()); s['top1']=float(np.sort(I[M>.3])[-1]) if (M>.3).any() else 0.; s['top3']=float(np.sort(I[M>.3])[-3:].mean()) if (M>.3).any() else 0.; s['bench']=talent(I,np.where(np.isin(np.arange(len(M)),np.argsort(-M)[:5]),0,M),5)
                        for j in range(6): s[f'part{j}']=talent(np.array([parts[pi[p],j] for p in K]),M,9)
                    else: s.update(tal10=0.,top1=0.,top3=0.,bench=0.,**{f'part{j}':0. for j in range(6)})
                L=hist[t]; n=len(L); s['n']=n; s['l5']=np.sum([k[1] for k in L[-5:]])/(min(n,5)+5); s['l10']=np.sum([k[1] for k in L[-10:]])/(min(n,10)+10); s['net']=np.sum([k[1] for k in L])/(n+10)
                s['luckw']=(W[t]-np.sum([1/(1+np.exp(-k[1]/7.)) for k in L]))/(n+10) if n else 0.
                s['o3']=np.sum([k[3] for k in L[-10:]])/(min(n,10)+5); s['t3']=np.sum([k[4] for k in L[-10:]])/(min(n,10)+5)
                hm=[k[1] for k in L if k[2]]; aw=[k[1] for k in L if not k[2]]; s['hsplit']=(np.sum(hm)/(len(hm)+15)-np.sum(aw)/(len(aw)+15))
                s['rest']=min(od-L[-1][0],5) if n else 5; s['g4']=sum(od-k[0]<=3 for k in L); s['g7']=sum(od-k[0]<=6 for k in L); s['trip']=next((i for i,k in enumerate(reversed(L)) if k[2]),n) if t==r.opp else next((i for i,k in enumerate(reversed(L)) if not k[2]),n); s['trip']=min(s['trip'],7)
                tot=sum(PL.v[p][1]/(PL.v[p][0]+2) for p in av if p in PL.v and PL.v[p][0]>0) or 1.
                s['cont']=sum(PL.v[p][1]/(PL.v[p][0]+2) for p in have&prev if p in PL.v and PL.v[p][0]>0)/tot
                # planned situations
                left=SEASON-N[t]; tenth=sorted([W[k]+0. for k in ab if conf[k]==conf[t]],reverse=True)[spot-1]; s['out']=float(tenth-W[t]>left and left>0)
                s['trade']=float(any(p in pteam and since.get(p,(None,99,0))[0]==t and since[p][2] and since[p][1]<10 and PL.v.get(p) and PL.v[p][1]/max(PL.v[p][0],1e-9)>=15 for p in have) or any(p in pteam and pteam[p]!=t and PL.v.get(p) and PL.v[p][1]/max(PL.v[p][0],1e-9)>=15 for p in have))
                top=sorted([p for p in av if ptg.get((t,p),0)>=5],key=lambda p:-PL.v[p][1]/PL.v[p][0])[:2]; s['star']=float(any(p in have and missed.get((t,p),0)>=5 for p in top))
                S.append(s)
                upd.append((t,[(k.pid,k.ok,k.min,k.gs,k.pts) for k in q.itertuples()],have))
            for k in S[0]:
                rec[k]=S[0][k]-S[1][k]; rec['h_'+k]=S[0][k]; rec['a_'+k]=S[1][k]
            if y>=2019:
                i,j=ix[r.gid,r.tid],ix[r.gid,r.opp]; ph,pa=Mc.pred(r.tid,r.opp); rec['rx2']=ph-pa; e=mu.per_poss({c:F[c][[i,j]] for c in F}); pc=(F['pace'][i]+F['pace'][j])/2; rec['cm']=(e[0]-e[1])*pc; rec['pc']=pc; rec['rxpace']=rec['rx2']*(pc-100)/5
                for c in F:
                    if c!='pace': rec['c_'+c]=F[c][i]-F[c][j]
                go=lambda t:mu.km(where[t],ab[r.tid]) if t in where else 0.
                rec['km2']=go(r.tid)-go(r.opp)
            rows.append(rec)
        for t,u,have in upd:
            PL.step(t,u,hl); lastlist[t]=have
            for p,okk,mi,gs,pp in u:
                if okk: missed[t,p]=0
                else: missed[t,p]=missed.get((t,p),0)+1
                if mi>0:
                    if pteam.get(p,t)!=t: since[p]=(t,0,True)
                    elif p in since: a,b,c=since[p]; since[p]=(a,b+1,c)
                    pteam[p]=t; ptg[t,p]=ptg.get((t,p),0)+1
            names={p for p,*_ in u}
            for (tt,p) in list(missed):
                if tt==t and p not in names: missed[tt,p]+=1     # not listed at all: also absent
        for r in g.itertuples():
            m=r.pts-r.opts
            for t,o,mm,hh in((r.tid,r.opp,m,1),(r.opp,r.tid,-m,0)):
                own=(r.tpm-.36*r.tpa) if hh else (r.o_tpm-.36*r.o_tpa); op=(r.o_tpm-.36*r.o_tpa) if hh else (r.tpm-.36*r.tpa)
                hist[t].append((od,mm,hh,3*op,3*own)); where[t]=ab[r.tid]
                if r.stype==2: N[t]+=1; W[t]+=mm>0
    if y>=2019: b=Mc.fit(G,dt.max()+1,mu0,hl*3,lam,carry); P0=b[2:].copy(); mu0=b[0]
    for v in PL.v.values():
        for i in range(4): v[i]*=.5
    print(y,len(rows),flush=True)
D=pd.DataFrame(rows); D=D[(D.st==2)&(D.y>=2019)]; D.to_parquet(outf)
if raw.rstrip('/')==ROOT+'/raw':
    H=pd.read_csv(ROOT+'/data/history.csv').merge(D,on='gid',suffixes=('','_n'))
    for a,b in(('dn','dn_n'),('tal','tal_n'),('rx','rx2'),('cm','cm') ,('km','km2')): print(a,b,'largest gap from history.csv',np.nanmax(abs(H[a]-H[b])).round(4),len(H))
