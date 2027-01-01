"""Best possible log loss and share of winners, anchored to the real Vegas games.
If a forecaster knew every true strength and lineup, his line would differ from Vegas by a random amount with variance d2 = (Vegas leftover) - (luck).
Win-scale spread s: how a line turns into a win chance. s is fitted on real results, twice (these seasons, and all seasons with lines)."""
from common import *; import json
P=pd.read_csv('predictions.csv'); v=P.vegas.values; w=(P.margin>0).values; left=(P.margin-P.vegas).var(); luck=json.load(open('variance.json'))['test 2024-26|drift, tonight lineup']['luck']; SE=1.95
z=np.linspace(-5,5,401); wz=norm.pdf(z); wz/=wz.sum(); ent=lambda p:-(p*np.log(p)+(1-p)*np.log(1-p)); rows=[]
print('Vegas leftover variance',round(left,1),'luck',round(luck,1),'+-',round(1.96*SE,1))
for sn,s in(('these seasons, 12.0',12.02),('2020-21 on, 12.4',12.4),('plain margin spread, 13.7',13.67)):
    pv=np.clip(norm.cdf(v/s),1e-9,1-1e-9); b0,a0=ent(pv).mean(),np.maximum(pv,1-pv).mean()
    for ln,lk in(('mid',luck),('most room',luck-1.96*SE),('least room',luck+1.96*SE)):
        r=lk/left; sb=s*np.sqrt(r); ex=s*np.sqrt(1-r); p=np.clip(norm.cdf((v[:,None]+ex*z)/sb),1e-12,1-1e-12); b=(ent(p)*wz).sum(1).mean(); a=(np.maximum(p,1-p)*wz).sum(1).mean(); rows.append(dict(scale=sn,luck=ln,luck_sd=lk**.5,vegas_expected=b0,best_ll=b,gain=b-b0,vegas_acc=a0,best_acc=a,anchored_ll=.5783+b-b0,anchored_acc=.6934+a-a0))
R=pd.DataFrame(rows); R.to_csv('floor.csv',index=False); print(R.round(4).to_string())
n=len(P); print('noise in the scores themselves: Vegas log loss +-',(1.96*ll(P.p_vegas,w).std()/n**.5).round(4),'winners +-',round(1.96*(.6934*.3066/n)**.5,4))
print('luck as share of all margin variance',round(luck/P.margin.var(),3),'| of what Vegas leaves over',round(luck/left,3),'| miss from luck alone about',round((P.margin-P.vegas).abs().mean()*np.sqrt(luck/left),2))
