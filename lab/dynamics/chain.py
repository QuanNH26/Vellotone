"""Plays sound through a mode as Equalizer APO would, offline on Linux: the GraphicEQ as a minimum-phase filter, then the real plug-ins under Wine.
See README.md for DYN_WORK, DYN_RUNS and WINEPREFIX."""
import numpy as np, base64, re, subprocess, os, tempfile, sys
from scipy.signal import oaconvolve
HERE=os.path.dirname(os.path.abspath(__file__)); W=os.environ.get('DYN_WORK','/tmp/dyn'); RUNS=os.environ.get('DYN_RUNS',W+'/runs')
MODES=os.path.join(HERE,'../../modes'); sys.path.insert(0,os.path.join(HERE,'..'))
FS=44100
def geq_fir(line,fs,n=1<<16,taps=16384):
    p=np.array([[float(a) for a in q.split()] for q in line.split(':',1)[1].split(';') if q.strip()])
    f=np.fft.rfftfreq(n,1/fs); f[0]=1e-3
    m=np.interp(np.log(f),np.log(p[:,0]),p[:,1])*np.log(10)/20
    c=np.fft.irfft(m,n); w=np.zeros(n); w[0]=1; w[1:n//2]=2; w[n//2]=1
    h=np.fft.irfft(np.exp(np.fft.rfft(c*w)),n)[:taps]; h[-2048:]*=np.hanning(4096)[2048:]; return h
def parse(mode):
    path=mode if os.path.exists(mode) else f'{MODES}/{mode}/mode.txt'
    pre=0; geq=None; vst=[]
    for l in open(path,encoding='utf-8'):
        if l.startswith('Preamp'): pre=float(re.search(r'-?[\d.]+',l)[0])
        elif l.startswith('GraphicEQ'): geq=l
        elif l.startswith('VSTPlugin'):
            m=re.search(r'\\([^\\"]+\.dll)" ChunkData "([^"]*)"',l); vst.append((m[1],base64.b64decode(m[2]).decode()))
    return pre,geq,vst
def vsts(x,vst,fs=FS,block=441):
    if not vst: return x
    d=tempfile.mkdtemp(dir=W); x.astype(np.float32).tofile(d+'/i')
    open(d+'/c','w').write(''.join(f'{W}/{a}\t{b}\n' for a,b in vst))
    r=subprocess.run(['/usr/lib/wine/wine64',W+'/host.exe',d+'/i',d+'/o',str(fs),str(block),d+'/c'],capture_output=True,text=True,env={'PATH':os.environ['PATH'],'HOME':W,'WINEPREFIX':os.environ.get('WINEPREFIX',W+'/wine'),'WINEDEBUG':'-all'})
    y=np.fromfile(d+'/o',np.float32).reshape(-1,2).astype(float); subprocess.run(['rm','-r',d]); return y
def linear(x,pre,geq,fs=FS):
    h=geq_fir(geq,fs)*10**(pre/20); return np.stack([oaconvolve(x[:,c],h)[:len(x)] for c in range(2)],1)
def run(mode,x,fs=FS):
    pre,geq,vst=parse(mode); return vsts(linear(x,pre,geq,fs),vst,fs)
