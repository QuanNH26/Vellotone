"""python3 final.py fitted.json: corrects the EQ with the real plug-ins until it meets the recordings, compares with the earlier modes, writes final.pkl"""
from check import *; import pickle,sys
MS={'W':['music_warm','music_balanced','music_detailed'],'M':['movie_balanced'],'O':['music_off']}
Pin=bands(stim[:,0]); n=len(Pin); Tm=np.arange(n)*.02
def b28(y): return bands(y[:,0])[:n]
def prep(g,v):
    ms=MS[g]; ieq=g!='O'; v=np.array(v,float); (Lp,Q,Lb,Rg),E=unpack(v,len(ms),ieq); out_=[]
    for i,m in enumerate(ms):
        gm=MAP['dolby_'+m]; eq=eqv(geq28(gm),E[i]); q,l=Q.copy(),Lb.copy()
        if ieq:   # the usual (pink noise) position of the two tilt stages belongs to the drawn curve
            D=d80('dolby_'+m,gm); G,GL=predict(D,Lp,Q,Lb,np.array([0,1.,0,1.,.1,.1,10.]),eq,1.); k=slice(int(28*50),int(34*50)); sh=np.median(G[k]-GL[k][:,None]-eq,0); dq,dl=sh[27],sh[0]
            q[[3,7,8]]-=dq; l[[3,7,8]]-=dl; eq=eq+shelf_mag('hi',2500,dq)+shelf_mag('lo',200,dl)
        Lp=Lp.copy()
        if not ieq: j=LK.index('gmax'); Lp[j]=min(Lp[j],10-eq.mean())      # Dolby was never seen above +10 dB here
        out_.append((m,eq,Lp,q,l,Rg,ieq))
    return out_
def measure(y,m,W_=None):
    D=b28(rec('dolby_'+m)); Y=b28(y); k=lambda z:10*np.log10((uf(z,25,axis=0)+1e-13)/(uf(Pin,25,axis=0)+1e-13))
    a,b=mark['noise_pink'][0]/FS,mark['steps'][1]/FS; w=(Tm>a+.5)&(Tm<b-.5)
    if m=='music_balanced': w&=~((Tm>31.8)&(Tm<33.6))
    return np.median((k(D)-k(Y))[w],0)
# the tone recording (warm, movie) shows less treble than the 80 s one: meet in the middle
HF={'music_warm':-.7,'movie_balanced':-.5}
T3={'movie_balanced':.04,'music_off':.04}      # faster made speech rhythm (Movie) and drums (Off) audible
def chain3(m,*a): pre,g,v=chain(*a); return pre,g,[(v[0][0],v[0][1]+f';t3={T3.get(m,.02)}')]+v[1:]
def one(a):
    m,eq,Lp,q,l,Rg,ieq=a; h=[]
    for it in range(4):
        c=chain3(m,eq,Lp,q,l,Rg,ieq); y=play(c,stim); y,_=al(y,stim) if it==0 else (np.vstack([y[132:],np.zeros((132,2))]),0); r=measure(y,m); h.append(round(float(np.sqrt(np.mean(r**2))),2))
        if it==3: break
        if it==2: eq=eq+HF.get(m,0)*np.clip(np.log2(CF/1800),0,1)
        r=np.convolve(np.pad(r,1,'edge'),[.2,.6,.2],'valid'); eq=eq+.8*r
    d=sgain(feats(rec('dolby_'+m)),feats(stim))[:,:n]; g=sgain(feats(y),feats(stim))[:,:n]; gm=MAP['dolby_'+m]
    return m,c,eq,h,d,g,y
def rmsw(g,d,m):
    w=(Tm>mark['noise_pink'][0]/FS+.1)&(Tm<mark['steps'][1]/FS-.1)
    if m=='music_balanced': w&=~((Tm>32.2)&(Tm<33.2))
    return np.sqrt(np.mean((g-d)[:,w]**2,1)).round(2)
def dl132(y): return np.vstack([y[132:],np.zeros((132,2))])
def main(srcs):
    jobs=[j for g,v in json.load(open(srcs[0])).items() for j in prep(g,v)]
    with cf.ThreadPoolExecutor(4) as ex: R=list(ex.map(one,jobs))
    for m,c,eq,h,d,g,y in R:
        old=sgain(feats(dl132(run(MAP['dolby_'+m],stim))),feats(stim))[:,:n]
        print(m,'EQ residual rms',h,'| rms vs Dolby full/low/mid/high: 2.1.0',rmsw(old,d,m),'new',rmsw(g,d,m))
        for a_,b_ in [(27,34),(43,50),(59,64),(65,66.5),(67,70),(70.6,71.5),(72,76)]:
            k=(Tm>=a_)&(Tm<b_); print('  ',a_,b_,'dolby',np.median(d[:,k],1).round(1),'2.1.0',np.median(old[:,k],1).round(1),'new',np.median(g[:,k],1).round(1))
    pickle.dump({m:(c,eq) for m,c,eq,*_ in R},open('final.pkl','wb'))
if __name__=='__main__': main(sys.argv[1:])
