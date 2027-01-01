import pandas as pd,matplotlib.pyplot as plt
d=pd.read_csv('out/six.csv').iloc[::-1];nm={'zoTS':'Own shooting (oTS)','zdTS':'Shooting allowed (dTS)','zoTOV':'Own turnovers (oTOV)','zdTOV':'Turnovers forced (dTOV)','zoOREB':'Own off. rebounds (oREB)','zdOREB':'Off. rebounds allowed (dREB)'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12});f,x=plt.subplots(figsize=(8,4.6),dpi=170)
x.axvline(0,color='#9c9c9c',lw=1.5);y=range(6);x.hlines(y,d.lo,d.hi,color='#257de0',lw=2.5);x.plot(d.est,y,'o',ms=9,color='#257de0',mec='white',mew=1.5)
x.set_yticks(list(y),[nm[k] for k in d.ch]);x.set_xlim(-1,1);x.set_ylim(-.6,5.6);x.set_xlabel('Extra points of lead lost per 1 SD (95% interval)',fontsize=10.5,color='#666666')
x.grid(axis='x',color='#e7e7e7',lw=.8);x.set_axisbelow(True);[k.set_visible(False) for k in x.spines.values()];x.tick_params(length=0,colors='#191919')
f.suptitle('No channel clearly predicts lost leads',x=.015,ha='left',fontsize=15,fontweight='bold',color='#191919');f.tight_layout();f.savefig('out/channel_coefficients.png')
