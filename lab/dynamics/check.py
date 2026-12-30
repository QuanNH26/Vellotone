"""Artefact checks on the real plug-ins: gain flutter, jumps up and down, peaks, distortion, drums that move what plays with them."""
from modes_out import *
rng=np.random.default_rng(3)
def pink(n): return probe.shaped_noise(n,'pink',rng)
def st(x): return np.stack([x,x],1)
def g20(y,x,k=3): i=fr(x[:,0]);o=fr(y[:,0]); return 10*np.log10(uf(o,k)/uf(i,k))
def lin(db,s): return np.full(int(s*FS),10**(db/20))
def tests():
    T={}
    n=12*FS; T['steady']=st(pink(n)*10**(-22/20))
    for q,l in [(-40,-14),(-34,-20),(-46,-10)]:
        env=np.r_[lin(q,6),lin(l,4),lin(q,4),lin(l,1),lin(q,4),lin(l,.3),lin(q,3)]; T[f'jump{q}/{l}']=st(pink(len(env))*env)
    t=np.arange(8*FS)/FS
    T['tone50']=st(10**(-6/20)*np.sin(2*np.pi*50*t)); T['tone1k']=st(10**(-6/20)*np.sin(2*np.pi*1000*t))
    # kick every 0.5 s over a steady 1.5 kHz pad 20 dB lower: how much the kick moves the pad
    t=np.arange(14*FS)/FS; ph=t%.5; kick=np.sin(2*np.pi*55*ph+6*(1-np.exp(-ph*40)))*np.exp(-ph*14)*10**(-5/20); pad=10**(-26/20)*sum(np.sin(2*np.pi*f*t) for f in (1300,1500,1800))/1.7
    T['drum']=st(kick+pad)
    m=pink(8*FS)*10**(-22/20); t=np.arange(2*FS)/FS; T['tone first']=st(np.r_[.1*np.sin(2*np.pi*12000*t),m]); T['silence first']=st(np.r_[0*t,m]); return T
TT=tests()
def al(y,x):   # take the plug-ins' own delay out
    a=x[FS:3*FS,0]; c=np.fft.irfft(np.fft.rfft(y[FS:3*FS,0],1<<18)*np.conj(np.fft.rfft(a,1<<18))); d=int(np.argmax(np.abs(c[:2000]))); return np.vstack([y[d:],np.zeros((d,2))]),d
def report(name,play_):
    ys=dict(zip(TT,cf.ThreadPoolExecutor(3).map(play_,TT.values()))); r=[]
    _,d=al(ys['steady'],TT['steady']); ys={k:np.vstack([y[d:],np.zeros((d,2))]) for k,y in ys.items()}; r.append(f'delay {d/FS*1000:.1f} ms')
    bp=lambda x,a,b:sosfilt(butter(4,(a,b),'bandpass',fs=FS,output='sos'),x)
    x,y=TT['steady'],ys['steady']; g=10*np.log10(fr(bp(y[:,0],500,2000))/fr(bp(x[:,0],500,2000)))[250:]; r.append(f'flutter mid {np.std(g-uf(g,100)):.2f} dB')
    for k in TT:
        if not k.startswith('jump'): continue
        g=g20(ys[k],TT[k]); s=[]
        for a,b in [(6,10),(10,14),(14,15),(15,19)]:
            i,j=int(a*50),int(b*50); fin=np.median(g[max(i+25,j-50):j]); e=g[i+2:j]-fin; bad=np.nonzero(uf(np.abs(e),5)>1.5)[0]; s.append(f'{g[i-5]:.0f}->{fin:.1f} {((bad[-1]+1)*.02 if len(bad) else 0):.2f}s')
        r.append(f'{k}: '+' | '.join(s)+f' peak {20*np.log10(np.abs(ys[k]).max()):.1f}')
    for k in ('tone50','tone1k'):
        y=ys[k][5*FS:7*FS,0]; f0=50 if k=='tone50' else 1000; S=np.abs(np.fft.rfft(y*np.hanning(len(y)))); b=f0*2; tot=S[20:].copy(); fund=S[b-6:b+7]; r.append(f'{k} THD+N {100*np.sqrt(max((S[20:]**2).sum()-(fund**2).sum(),0)/(fund**2).sum()):.2f}% out {20*np.log10(np.abs(y).max()):.1f}')
    x,y=TT['drum'],ys['drum']; e=lambda z:fr(sosfilt(butter(4,(1000,2200),'bandpass',fs=FS,output='sos'),z[:,0])); g=10*np.log10(uf(e(y),2)/uf(e(x),2))[300:650]; r.append('peak in first 60 ms after a jump up, dB over steady: '+' '.join(f'{(lambda o,i:np.max(uf(o,2)[i:i+3])-np.median(o[i+60:i+190]))(10*np.log10(fr(ys[k][:,0])),300):.1f}' for k in TT if k.startswith('jump')));r.append(f'drum moves pad p5-p95 {np.percentile(g,95)-np.percentile(g,5):.1f} dB')
    hi=lambda y:10*np.log10(fr(sosfilt(butter(4,5000,'high',fs=FS,output='sos'),y[:,0])))[150:400]; r.append(f"treble of music after a lone 12 kHz tone {np.mean(hi(ys['tone first'])-hi(ys['silence first'])):.1f} dB (0 is right)")
    print('##',name); print('\n'.join('   '+a for a in r),flush=True)
