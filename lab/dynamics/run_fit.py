"""python3 run_fit.py W|M|O start.pkl result.pkl seconds seed sigma   (W = Warm, Balanced and Detailed together; M = Movie; O = Off)
start.pkl '-' begins from the values in fit.py."""
from fit import *; from pump import *; import sys,pickle
g,src,dst,secs,seed,sig=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),int(sys.argv[5]),float(sys.argv[6])
ms={'W':['music_warm','music_balanced','music_detailed'],'M':['movie_balanced'],'O':['music_off']}[g]
gm=[MAP['dolby_'+m] for m in ms]; bases=[geq28(m) for m in gm]
DS=[(d80('dolby_'+m,k),i,1.) for i,(m,k) in enumerate(zip(ms,gm))]
if g=='W': DS+=[(dlev('dolby_mw',gm[0]),0,2.),(dieq('dolby_mw',gm[0]),0,2.)]
if g=='M': DS+=[(dlev('dolby_movie',gm[0]),0,1.),(dieq('dolby_movie',gm[0]),0,1.2)]
if g=='O': LB['gmax']=(9,3,9.5)
ieq=g!='O'; x0=specs(len(ms),ieq)[:,0] if src=='-' else pickle.load(open(src,'rb'))[0]
B_=specs(len(ms),ieq); x0=np.clip(x0,B_[:,1],B_[:,2]); print('start',cost(x0,DS,bases,ieq,True),flush=True)
PD=pdata(gm[0])
def prior(v):
    (Lp,Q,Lb,Rg),E=unpack(v,len(ms),ieq); r=pump(PD,Lp,Q,Lb,Rg,eqv(bases[0],E[0]),float(ieq)); return sum(.6*max(0,a-.6) for a in r)
print('pump0',prior(x0),flush=True)
v,f=fit(DS,bases,ieq,x0=x0,secs=secs,seed=seed,sigma=sig,prior=prior); print('pump',prior(v)); pickle.dump((v,f),open(dst,'wb'))
(Lp,Q,Lb,Rg),E=unpack(v,len(ms),ieq); print(g,seed,cost(v,DS,bases,ieq,True)); 
for K,a in [(LK,Lp),(QB,Q),(LBB,Lb),(RB,Rg)]: print({k:round(float(z),3) for k,z in zip(K,a)})
print(E.round(2).tolist())
