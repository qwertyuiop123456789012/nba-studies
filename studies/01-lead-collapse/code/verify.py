import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open('tests.py').read())
import statsmodels.formula.api as smf
f=smf.ols('S~L_P+L_H+T_P+T_H+lead+E+C(season)',d).fit(cov_type='cluster',cov_kwds={'groups':d.season*100+d.team})
print('H2 statsmodels',f.params[['L_P','L_H']].round(3).to_dict(),f.conf_int().loc[['L_P','L_H']].round(3).values.tolist());t=f.t_test('L_P-L_H=0');print(t.effect.round(3),t.conf_int().round(3),'p',f.pvalues[['L_P','L_H']].round(3).to_dict(),t.pvalue.round(3))
f6=smf.ols('S~'+'+'.join(['L_'+k for k in SIX]+['T_'+k for k in SIX])+'+lead+E+C(season)',d).fit(cov_type='cluster',cov_kwds={'groups':d.season*100+d.team})
print('joint leader six p',float(f6.wald_test(','.join(f'L_{k}=0' for k in SIX),scalar=True).pvalue),'all twelve p',float(f6.wald_test(','.join(f'{s}_{k}=0' for s in'LT' for k in SIX),scalar=True).pvalue))
f3=smf.ols('final~half*T+spread+C(season)',ou).fit(cov_type='HC1');print('H3 sm',f3.params['half:T'].round(4),f3.conf_int().loc['half:T'].round(4).tolist(),f3.pvalues['half:T'].round(3))
print('leads 10+: mean lead',d.lead.mean().round(2),'clusters',(d.season*100+d.team).nunique(),'mean E',d.E.mean().round(2))
e0=smf.ols('S~I(lead)+E+C(season)',d).fit();print('lead coef',e0.params['I(lead)'].round(3),e0.params['E'].round(3))
print('--- planted effect recovered? (add 0.8 pts per SD of P)');d2=d.copy();d2['S']+=.8*d2.L_P;X=d2[['L_P','L_H','T_P','T_H','lead','E']];e,b=boot(d2.S,X,d2.season,d2.season*100+d2.team,B=500);print(e[0].round(3),ci(b[:,0]))
q=ou.copy();q['final']=q.final-.05*q.half*q['T'];e,b=boot(q.final,np.column_stack([q.half,q.spread,q['T'],q.half*q['T']]),q.season,B=500);print('planted -0.05:',e[3].round(4),ci(b[:,3]))
print('--- EXPLORATORY walk with b=1, g and intercept free')
y=tr.final-tr.half;A=np.column_stack([np.ones(len(tr)),tr.spread]);k=np.linalg.lstsq(A,y,rcond=None)[0];sd=(y-A@k).std();mu=te.half+k[0]+k[1]*te.spread;p=norm.cdf(mu/sd);w=(te.final>0);ll=-(w*np.log(p)+(1-w)*np.log(1-p));dd=(ll.to_numpy()-pr['revert'][0]);r=np.random.default_rng(9);bb=[dd[r.integers(0,len(dd),len(dd))].mean() for _ in range(2000)];print(k.round(3),sd.round(2),ll.mean().round(4),dd.mean().round(4),np.percentile(bb,[2.5,97.5]).round(4))
print('--- is pull-back rate constant? paired');s=pd.factorize(M.season)[0];Y=M.final.to_numpy(float);r=np.random.default_rng(4);o=[]
for _ in range(1000):
    w=np.zeros(len(M));
    w=r.multinomial(len(M),np.full(len(M),1/len(M))).astype(float)
    ks=[-np.log(wls(Y,M[[c_,'spread']].to_numpy(float),s,w)[0])/t_*100 for c_,t_ in(('half',24),('midq3',18),('endq3',12))];o.append([ks[2]-ks[0]])
print('endq3 minus half %/min',np.mean(o).round(3),ci(np.ravel(o)))
print('test-set H1 slope 2024-26',boot(te.final,te[['half','spread']],te.season,B=500)[0].round(3))
