"""How far can the estimated luck be from the luck that really happened in the same games? Made-up seasons with the test games' real schedule."""
import sys; src=open('s5_variance.py').read(); exec(src[:src.index('out={}')]); from multiprocessing import Pool
def one(s):
    g=np.random.default_rng(100+s); Ds=[prep(y,FX) for y in TEST]; ee=0.; n=0
    for D in Ds: K=26.3*D['same']+6.4*D['same']*np.exp(-D['dt']/50.); e=g.normal(size=D['n'])*176.7**.5; D['m']=np.linalg.cholesky(K+1e-6*np.eye(D['n']))@g.normal(size=D['n'])+e; ee+=e@e; n+=D['n']
    o=minimize(lambda z:nll(np.array([z[0],z[1],0,z[2],np.clip(z[3],1,6)]),Ds,(1,0)),np.log([25,7,175,45]),method='Nelder-Mead',options=dict(maxiter=90,xatol=.04,fatol=.05)); return np.exp(o.x[2]),ee/n
if __name__=='__main__':
    import os; os.environ['OPENBLAS_NUM_THREADS']='1'
    R=[]
    for s in range(12): R.append(one(s)); a=np.array(R); print(s,a[-1].round(1),'mean error',(a[:,0]-a[:,1]).mean().round(2),'sd of error',(a[:,0]-a[:,1]).std().round(2),flush=True)
