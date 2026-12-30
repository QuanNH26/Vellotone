"""What the numbers are fitted to: the 80 s recording of a mode, and for Warm and Movie also the level-jump and the tone recording."""
from model import *
import cma, sys
AN=np.log([50,150,400,1000,2500,6000,12000]); 
def eqv(base,c): return base+np.interp(np.log(CF),AN,[c[0],c[0],(c[0]+c[1])/2,c[1],(c[1]+c[2])/2,c[2],c[2]])
def tf(x,geqmode):
    pre,geq,_=parse(geqmode); y=linear(np.stack([x,x],1),pre,geq)[:,0]
    return ieqmodel.feature(y,band='high'),ieqmodel.feature(y,band='low')
def d80(l,gm):
    x=stim[:,0]; P=bands(x); n=len(P); fx=feats(stim)[:,:n]; fd=feats(rec(l))[:,:n]; T=np.arange(n)*.02
    d=sgain(fd,fx).T; w=np.zeros((n,4)); a,b=mark['noise_pink'][0]/FS,mark['steps'][1]/FS; w[(T>a+.1)&(T<b-.1)]=1
    s=np.ones(n)
    for k in mark:
        if k.startswith('sweep_'):
            p,q=[v/FS for v in mark[k]]; m=(T>p+.1)&(T<q-.1)
            if k in('sweep_L','sweep_R'): s[(T>=p-.02)&(T<=q+.02)]=.5
            if k!='sweep_R':
                for c in range(4): w[m&(10*np.log10(uf(fx[c],5)+1e-12)>10*np.log10(uf(fx[0],5)+1e-12)-6),c]=.3
    st=mark['steps'][0]/FS; w[(T>st+11.98)&(T<st+18)]*=2; w[(T>st+5.98)&(T<st+8)]*=2
    if 'music_balanced' in l: w[(T>32.2)&(T<33.2)]=0
    w[:,0]*=1.5
    xr=np.where(s[:,None]<1,stim[:n*882:882,:1]*0,0)
    if True:                                      # detection power: silent left channel during sweep_R
        Pd=bands(stim[:,1]); Pdet=(P+Pd)/2
    return dict(P=P,Pdet=Pdet,F=tf(stim.mean(1),gm),d=d,w=w,n=n,kind='80')
def dlev(l,gm):
    x,_=levprobe.stimulus(); P=bands(x); z=np.load(f'{RUNS}/lev_{l}.npz'); n=min(len(P),len(z['t'])); i=10**(z['in_db'][:n]/10); o=i*10**(z['gain_db'][:n]/10)
    d=10*np.log10(uf(o,5)/uf(i,5)); w=np.ones(n); T=np.arange(n)*.02; w[T<.5]=0; w[(T>16)&(T<24)]=.25
    for q in np.cumsum([s for _,s in levprobe.SCHEDULE])[:-1]: w[(T>q-.02)&(T<q+1.5)]*=2
    return dict(P=P[:n],Pdet=P[:n],F=tf(x,gm),d=d,w=w,n=n,kind='lev')
def dieq(l,gm):
    x,_=ieqprobe.stimulus(); P=bands(x); z=np.load(f'{RUNS}/ieq_{l}.npz'); n=len(P)
    k=((z['t'][:,None]+np.linspace(-.24,.24,13))/.02).astype(int); w=np.where(z['tilt']<-4,.3,1.); w[z['t']<1]=0
    return dict(P=P,Pdet=P,F=tf(x,gm),z=z,k=np.clip(k,0,n-1),w=w,n=n,kind='ieq')
WBH=np.stack([(CF>63/1.1)&(CF<250*1.1),(CF>=500/1.1)&(CF<=2000*1.1),(CF>=4000/1.1)&(CF<=12000*1.1)]).astype(float); WBH/=WBH.sum(1,keepdims=True)
def predict(D,Lp,Q,Lb,Rg,EQ,use):
    G,GL=sim(D['Pdet'][:D['n']],D['F'][0][:D['n']],D['F'][1][:D['n']],Lp,Q,Lb,Rg,SH['hi'],SH['lo'],EQ,use); return G,GL
def resid(D,G):
    if D['kind']=='ieq':
        g=np.stack([np.mean((10**(G/10)@WBH.T)[D['k']][:,:,c],1) for c in range(3)],1); g=10*np.log10(g); z=D['z']
        return np.stack([g[:,0]-g[:,1]-z['low'],g[:,2]-g[:,1]-z['high']],1),np.repeat(D['w'][:,None],2,1)
    i,o=out(D['P'][:D['n']],G)
    if D['kind']=='lev': return (10*np.log10(uf(o[:,0],5)/uf(i[:,0],5))-D['d'])[:,None],D['w'][:,None]
    return 10*np.log10((uf(o,5,axis=0)+1e-14)/(uf(i,5,axis=0)+1e-14))-D['d'],D['w']
def rob(r,w): return np.sqrt((w*np.minimum(r*r,36+.2*r*r)).sum()/w.sum())
# name: (x0, lo, hi)
LB={'ts':(.15,.1,.6),'evd':(8,7,14),'gate':(6,4,16),'tiu':(43,2,90),'tid':(6,.3,30),'evr':(10,7,14),'tl':(20,12,28),'dq':(2,-6,10),'g0':(5,0,12),'k':(.45,.1,.75),'L0':(-32,-32.001,-31.999),'gmin':(-1,-6,3),'gmax':(12,3,14),
 'c0':(4.5,-2,12),'cs':(.6,0,1.2),'cL':(-18,-30,-8),'ck':(.05,0,.5),'tfa':(.14,.08,.6),'tfr':(.4,.3,3),'tff':(.03,.02,.3)}
QB={'ts':(.05,.02,2),'tru':(3,.3,30),'trd':(30,2,60),'b0':(-1.7,-8,6),'a':(.2,0,1),'c':(.45,0,1),'f0':(0,-.001,.001),'gmin':(-4,-9,1),'gmax':(2.5,0,8),'tg':(.1,.02,1),'base':(0,-.001,.001),'fmin':(-10,-28,-3),'fmax':(10,5,17)}
LBB={'ts':(1,.02,6),'tru':(1,.3,40),'trd':(40,2,64),'b0':(4,-2,9),'a':(.4,0,1),'c':(0,-.5,.5),'f0':(8,7.999,8.001),'gmin':(0,-4,3),'gmax':(4,1,8),'tg':(.1,.02,3),'base':(0,-.001,.001),'fmin':(3,-4,7),'fmax':(12,8.5,20)}
RB={'th1':(-25,-40,-5),'r1':(1.4,1.02,3),'th2':(-27,-45,-5),'r2':(1.4,1.02,3),'at':(.073,.02,.3),'rt':(.24,.1,1.5),'kn':(10.2,10.199,10.201)}
def specs(nm,ieq=True): 
    s=[('L',LB)]+([('Q',QB),('B',LBB)] if ieq else [])+[('R',RB)]; b=[v for _,g in s for v in g.values()]; b+=[(0,-6,6)]*(3*nm)
    return np.array(b,float)
def unpack(v,nm,ieq=True):
    i=0; r=[]
    for g in [LB,QB,LBB,RB]:
        if not ieq and g in (QB,LBB): r.append(np.array([z[0] for z in g.values()],float)); continue
        r.append(np.array(v[i:i+len(g)])); i+=len(g)
    return r,np.reshape(v[i:],(nm,3))
def cost(v,DS,bases,ieq=True,full=False,prior=None):
    (Lp,Q,Lb,Rg),E=unpack(v,len(bases),ieq); tot=0; rs=[]
    for D,mi,wt in DS:
        G,_=predict(D,Lp,Q,Lb,Rg,eqv(bases[mi],E[mi]),1. if ieq else 0.); r,w=resid(D,G); c=rob(r,w); rs.append((D['kind'],mi,round(float(np.sqrt((w*r*r).sum(0)/w.sum(0)).mean()),2))); tot+=wt*c
    if prior is not None: tot+=prior(v)
    return (tot,rs) if full else tot
def fit(DS,bases,ieq,x0=None,secs=60,seed=1,prior=None,sigma=.2):
    B_=specs(len(bases),ieq); lo,hi=B_[:,1],B_[:,2]; x=B_[:,0] if x0 is None else x0
    u=np.clip((x-lo)/(hi-lo),.001,.999); f=lambda u:cost(lo+np.clip(u,0,1)*(hi-lo),DS,bases,ieq,prior=prior)
    es=cma.CMAEvolutionStrategy(u,sigma,{'bounds':[0,1],'timeout':secs,'verbose':-9,'seed':seed,'popsize':20}); es.optimize(f)
    v=lo+np.clip(es.result.xbest,0,1)*(hi-lo); return v,es.result.fbest
