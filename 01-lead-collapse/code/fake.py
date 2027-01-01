import numpy as np,pandas as pd
from survival import *
r=np.random.default_rng(0);n=17000
def make(shrink,noise):
    st=r.normal(2.3,6.5,n);h=st/2+r.normal(0,9.5,n);f=h+st/2-(1-shrink)*(h-st/2)+r.normal(0,9.5,n)
    return pd.DataFrame({'season':r.integers(0,14,n),'half':h,'final':f,'spread':st+r.normal(0,noise,n)})
for t in(1.,.75):
  for ns in(0,3,6):
    d=make(t,ns);a=slope(d,'half',B=300);c=slope(d,'half',None,B=50);b=band(d,'half',B=300)
    print(f"true slope {t}  strength error {ns}: got {a['b']:.3f} [{a['lo']:.3f},{a['hi']:.3f}] g {a['g']:.2f} | no control {c['b']:.3f} | up-20 {b['est']:.1f} [{b['lo']:.1f},{b['hi']:.1f}]")
