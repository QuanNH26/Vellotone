"""The model behind leveler.c (v=2) and the two-band regulator after it, in 28 third-octave bands and 20 ms steps. `sim` is the same calculation as
frame_gain2 and the tilt stages in lab/soundmode/native/leveler.c, except that it averages the level over 40 ms for jumps (t3)."""
from recordings import *
from soundmode import ieqprobe, ieqmodel
import numba as nb, json
FRN=882
CF=np.geomspace(31.5,16000,28); R=CF[1]/CF[0]                       # 1/3 octave
NF=2048; ff=np.fft.rfftfreq(NF,1/FS)
IDX=np.clip(np.round(np.log(np.maximum(ff,1)/CF[0])/np.log(R)).astype(int),0,27); IDX[ff>18500]=-1
def bands(x):
    m=len(x)//FRN; w=np.hanning(NF+2)[1:-1]; pad=np.r_[np.zeros((NF-FRN)//2),x,np.zeros(NF)]
    fr_=np.lib.stride_tricks.sliding_window_view(pad,NF)[::FRN][:m]
    P=np.abs(np.fft.rfft(fr_*w,axis=1))**2; out=np.zeros((m,28))
    for b in range(28): out[:,b]=P[:,IDX==b].sum(1)
    out*=2/(NF*(w**2).sum()); return out
WB=np.stack([np.ones(28)]+[np.abs(__import__('scipy.signal',fromlist=['sosfreqz']).sosfreqz(butter(4,b,'bandpass',fs=FS,output='sos'),CF,fs=FS)[1])**2 for b in B.values()])
def shelf_mag(kind,f0,g):      # RBJ shelf S=1, |H|^2 dB on CF for gain grid
    A=10**(g/40); w=2*np.pi*f0/FS; cw=np.cos(w); al=np.sin(w)/2*np.sqrt(2); s=2*np.sqrt(A)*al
    sg=1 if kind=='hi' else -1
    b=[A*((A+1)+sg*(A-1)*cw+s),-sg*2*A*((A-1)+sg*(A+1)*cw),A*((A+1)+sg*(A-1)*cw-s)]
    a=[(A+1)-sg*(A-1)*cw+s,sg*2*((A-1)-sg*(A+1)*cw),(A+1)-sg*(A-1)*cw-s]
    z=np.exp(-1j*2*np.pi*CF/FS); return 20*np.log10(abs((b[0]+b[1]*z+b[2]*z*z)/(a[0]+a[1]*z+a[2]*z*z)))
GG=np.arange(-14,14.01,.25)
SH={k:np.array([shelf_mag(k,f,g) for g in GG]) for k,f in [('hi',2500),('lo',200)]}
LK=['ts','evd','gate','tiu','tid','evr','tl','dq','g0','k','L0','gmin','gmax','c0','cs','cL','ck','tfa','tfr','tff']
QK=['ts','tru','trd','b0','a','c','f0','gmin','gmax','tg','base','fmin','fmax']
RK=['th1','r1','th2','r2','at','rt','kn']         # regulator: band1 1240-6840, band2 >6840 (rms ~ 1 frame)
@nb.njit(cache=True)
def sim(Pin,Fq,Fl,Lp,Q,Lb,Rg,SHh,SHl,EQ,use):
    n=Pin.shape[0]; dt=.02
    co=lambda t: np.exp(-dt/max(t,1e-3))
    G=np.zeros((n,28)); GL=np.zeros(n)
    ts,evd,gate,tiu,tid,evr,tl,dq,g0,k,L0,gmin,gmax,c0,cs,cL,ck,tfa,tfr,tff=Lp
    as_,a3,aiu,aid,afa,afr,aff=co(ts),co(.04),co(tiu),co(tid),co(tfa),co(tfr),co(tff)
    asl=co(1.5); primed=False; pn=0; pacc=0.; S=S3=1e-8; I=-40.;Ls=-40.;Lq=-40.;hot=False;tm=0.; F=0.; g=0.; evc=0
    qS=qR=Q[6]; qg=Q[3]; lS=lR=Lb[6]; lg=Lb[3]
    e1=e2=0.; r1=r2=0.
    ish=lambda v: min(max((v+14)/.25,0),111.999)
    for i in range(n):
        # gains applied in this frame come from previous frame (qg, lg, g)
        sh=np.zeros(28)
        if use>0:
            u=ish(qg-Q[10]); j=int(u); u-=j; sh+=SHh[j]*(1-u)+SHh[j+1]*u
            u=ish(lg-Lb[10]); j=int(u); u-=j; sh+=SHl[j]*(1-u)+SHl[j+1]*u
        b1=b2=0.; p=0.
        gb=np.empty(28)
        for b in range(28):
            y=Pin[i,b]*10**((sh[b]+EQ[b])/10); p+=y; y*=10**(g/10); gb[b]=sh[b]+EQ[b]+g
            if CF[b]>6840: b2+=y
            elif CF[b]>1240: b1+=y
        # regulator
        if Rg[1]>1:
            ar,al=co(Rg[4]),co(Rg[5]); kn=Rg[6]
            for q in range(2):
                P=b1 if q==0 else b2; x=10*np.log10(P+1e-12)-Rg[2*q]; s=1-1/Rg[2*q+1]
                t=0. if x<=-kn else (s*(x+kn)**2/(4*kn) if x<kn else s*x)
                if q==0: r1=(ar if t>r1 else al)*r1+(1-(ar if t>r1 else al))*t
                else: r2=(ar if t>r2 else al)*r2+(1-(ar if t>r2 else al))*t
            for b in range(28): gb[b]-= r2 if CF[b]>6840 else (r1 if CF[b]>1240 else 0.)
        G[i]=gb; GL[i]=g
        # analysis
        if p<3e-7: continue
        fq=min(max(Fq[i],Q[11]),Q[12]); fl=min(max(Fl[i],Lb[11]),Lb[12])
        if not primed:
            pn+=1; pacc+=p
            if pn<10: continue
            S=S3=pacc/pn; Ls=10*np.log10(S); I=max(10*np.log10(S)-8,-47.); primed=True; qS=qR=fq; lS=lR=fl
            L=10*np.log10(S); gs=min(max(g0+k*(L0-I),gmin),gmax); F=max(0.,gs-(c0-cs*max(0.,L-cL)-ck*(I-L0))); g=gs-F; continue
        S3=a3*S3+(1-a3)*p; S=as_*S+(1-as_)*p
        if abs(10*np.log10(S3/S))>evd: S=S3; evc=10
        elif evc>0: evc-=1
        L=10*np.log10(S)
        gs0=min(max(g0+k*(L0-I),gmin),gmax)
        if L>=I-gate:
            a=aiu if L>I else aid; I=a*I+(1-a)*L
        tm+=dt
        if (not hot) and L>Ls+evr: hot=True; tm=0.; Lq=Ls
        elif L<Ls-evr:
            if hot and tm<tl: I=min(I,Lq+dq)
            hot=False
        Ls=asl*Ls+(1-asl)*L
        gs=min(max(g0+k*(L0-I),gmin),gmax)
        F=max(0.,F+gs-gs0) if gs>gs0+.5 else F
        t=max(0.,gs-(c0-cs*max(0.,L-cL)-ck*(I-L0)))
        a=aff if evc>0 else (afa if t>F else afr)
        F=a*F+(1-a)*t; g=gs-F
        if -32<Fq[i]<20:       # a lone low or high tone says nothing about the tone of the music
            a=co(Q[0]); qS=a*qS+(1-a)*fq; a=co(Q[1]) if qS>qR else co(Q[2]); qR=a*qR+(1-a)*qS
        T=min(max(Q[3]-Q[4]*(qS-Q[6])-Q[5]*(qR-Q[6]),Q[7]),Q[8]); a=co(Q[9]); qg=a*qg+(1-a)*T
        if Fl[i]>-25:
            a=co(Lb[0]); lS=a*lS+(1-a)*fl; a=co(Lb[1]) if lS>lR else co(Lb[2]); lR=a*lR+(1-a)*lS
        T=min(max(Lb[3]-Lb[4]*(lS-Lb[6])-Lb[5]*(lR-Lb[6]),Lb[7]),Lb[8]); a=co(Lb[9]); lg=a*lg+(1-a)*T
    return G,GL
def out(Pin,G):   # predicted gain (dB) of full/low/mid/high, 100 ms
    Po=Pin*10**(G/10); return Pin@WB.T, Po@WB.T
def geq28(mode):
    pre,geq,_=parse(mode); p=np.array([[float(a) for a in q.split()] for q in geq.split(':',1)[1].split(';') if q.strip()]); return pre+np.interp(np.log(CF),np.log(p[:,0]),p[:,1])
