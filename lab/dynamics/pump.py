"""Drums over a quiet chord, and noise in the rhythm of speech: the gain should hardly move with either. Part of the cost in run_fit.py."""
from fit import *
def _sig():
    rng=np.random.default_rng(5); t=np.arange(12*FS)/FS; ph=t%.5
    kick=np.sin(2*np.pi*55*ph+6*(1-np.exp(-ph*40)))*np.exp(-ph*14)*10**(-5/20); pad=10**(-26/20)*sum(np.sin(2*np.pi*f*t) for f in (1300,1500,1800))/1.7
    n=len(t); sp=probe.shaped_noise(n,'pink',rng)*10**(-20/20)              # speech rhythm: 4 syllables a second, a 0.35 s pause every 2.5 s
    env=(.15+.85*np.abs(np.sin(2*np.pi*2*t)))*np.where(t%2.5>2.15,.02,1); return [kick+pad,sp*env]
_S=_sig()
def pdata(gm): return [(bands(x),tf(x,gm)) for x in _S]
def pump(PD,Lp,Q,Lb,Rg,EQ,use):
    r=[]
    for P,F in PD:
        G,GL=sim(P,F[0],F[1],Lp,Q,Lb,Rg,SH['hi'],SH['lo'],EQ,use); g=G[200:,14]; r.append(np.percentile(g,95)-np.percentile(g,5))
    return r
