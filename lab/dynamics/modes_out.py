"""Turns the fitted numbers into plug-in settings and a GraphicEQ line."""
from fit import *; import base64
def chunk(Lp,Q,Lb,ieq=True):
    d=dict(zip(LK,Lp)); c={'v':2}; c.update(d); c['i0']=-47
    if ieq:
        c['ieq']=1; c.update({('q_'+k):v for k,v in zip(QB,Q)}); c['q_fh']=2500; c['bass']=1; c.update({('l_'+k):v for k,v in zip(LBB,Lb)}); c['l_fl']=200
    return ';'.join(f'{k}={v:.4g}' for k,v in c.items())
def reg(Rg,cal=(0,0)):
    t1,r1,t2,r2,at,rt,kn=Rg
    s='mb_compressor_stereo;mode=1;slope=0;envb=0;cbe_1=1;cbe_2=1;cbe_3=0;cbe_4=0;cbe_5=0;cbe_6=0;cbe_7=0;sf_1=1240;sf_2=6840;ce_0=0'
    for i,(t,r) in enumerate([(t1+cal[0],r1),(t2+cal[1],r2)],1):
        s+=f';ce_{i}=1;scm_{i}=1;scr_{i}=4;al_{i}={t:.2f}dB;cr_{i}={r:.3f};at_{i}={at*1000:.0f};rt_{i}={rt*1000:.0f};kn_{i}=-10.2dB;mk_{i}=0dB;rrl_{i}=-100dB'
    return s
PEAK=['compressor_stereo;envb=0;scm=1;scs=5;scr=4;al=-6.3dB;cr=4.3;at=1.7;rt=86;kn=-4.4dB;mk=0dB;rrl=-100dB','limiter_stereo;boost=0;alr=0;th=-1dB;at=3;rt=20;lk=3']
GF=[int(p.split()[0]) for p in parse('dolby-music-off')[1].split(':',1)[1].split(';')]
def geq_text(eq28):
    v=np.interp(np.log(GF),np.log(CF),eq28); pre=v.max(); return round(float(pre),1),'GraphicEQ: '+'; '.join(f'{f} {x-pre:.1f}' for f,x in zip(GF,v))
def chain(eq28,Lp,Q,Lb,Rg,ieq=True,cal=(0,0),dll='MemLeveler.dll'):
    pre,g=geq_text(eq28); Lp=np.array(Lp,float).copy()       # Preamp 0: the overall gain sits in the leveler, so that nothing clips while a plug-in is missing
    for k in ('L0','cL'): Lp[LK.index(k)]-=pre
    for k in ('g0','gmin','gmax','c0'): Lp[LK.index(k)]+=pre
    return 0.,g,[(dll,chunk(Lp,Q,Lb,ieq)),('VellotoneLSP.dll',reg(Rg,cal))]+[('VellotoneLSP.dll',p) for p in PEAK]
def play(ch,x,fs=FS): pre,g,v=ch; return vsts(linear(x,pre,g,fs),v,fs)
