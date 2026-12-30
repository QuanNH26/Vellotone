"""The Dolby recordings, and how much louder each band comes out than it went in (dB, every 20 ms)."""
from chain import *
from soundmode import levprobe
from scipy.ndimage import uniform_filter1d as uf
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
import importlib.util, concurrent.futures as cf, functools
sp=importlib.util.spec_from_file_location('probe',os.path.join(HERE,'../dolby-probe/probe.py')); probe=importlib.util.module_from_spec(sp); sp.loader.exec_module(probe)
stim,mark,_=probe.build_stimulus(); stim=stim.astype(float)
MAP={'dolby_music_warm':'music-warm-dolby3','dolby_music_balanced':'dolby-music-balanced','dolby_music_detailed':'dolby-music-detailed','dolby_music_off':'dolby-music-off','dolby_movie_balanced':'movie-dolby2'}
def rec(l): return wavfile.read(f'{RUNS}/{l}_rec.wav')[1].astype(float)
B={'low':(63,250),'mid':(500,2000),'high':(4000,12000)}
def fr(x,n=882): m=len(x)//n; return np.mean(x[:m*n].reshape(m,n)**2,1)
def feats(x):  # powers per 20ms: full + bands
    x=x[:,0] if x.ndim==2 else x
    return np.stack([fr(x)]+[fr(sosfilt(butter(4,b,'bandpass',fs=FS,output='sos'),x)) for b in B.values()])
def sgain(o,i,k=5): return 10*np.log10((uf(o,k,axis=1)+1e-14)/(uf(i,k,axis=1)+1e-14))
SEG=['noise_pink','noise_bass','noise_bright','noise_pink2','steps']
def table(name,y,fx,fd):
    fy=feats(y); T=np.arange(fx.shape[1])*.02; g=sgain(fy,fx); d=sgain(fd,fx); res={}
    for s in SEG:
        a,b=[q/FS for q in mark[s]]
        for c,(p,q) in enumerate([(a+.2,a+1.2),(a+1.2,b-3),(b-3,b)] if s!='steps' else [(a+.5,a+5.8),(a+6.05,a+6.5),(a+6.5,a+9),(a+9,a+11.9),(a+12.1,a+12.6),(a+12.6,a+15),(a+15,a+18)]):
            w=(T>=p)&(T<q); res[f'{s[-6:]}{c}']=(np.median(d[:,w],1),np.median(g[:,w],1))
    a0=mark['noise_pink'][0]/FS; b0=mark['steps'][1]/FS; w=(T>a0+.2)&(T<b0)
    return res,np.sqrt(np.mean((g-d)[:,w]**2,1)),g,d
