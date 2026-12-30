"""python3 compare_recordings.py final.pkl: the level-jump and the tone recording against the earlier and the new Warm and Movie"""
from final import *; from soundmode import ieqprobe
C=pickle.load(open(sys.argv[1],'rb')); xl,_=levprobe.stimulus(); xi,tilt=ieqprobe.stimulus(); st=lambda x:np.stack([x,x],1)
def lv(y,x): return 10*np.log10(uf(fr(y),5)/uf(fr(x),5))
def job(a):
    m,l,play_=a; y=dl132(play_(st(xl)))[:,0]; z=np.load(f'{RUNS}/lev_{l}.npz'); i=10**(z['in_db']/10); d=10*np.log10(uf(i*10**(z['gain_db']/10),5)/uf(i,5)); g=lv(y,xl)[:len(d)]; e=(g-d)[50:-50]
    yi=dl132(play_(st(xi)))[:,0]; t,_,lo,hi=ieqprobe.analyse(xi,yi,tilt); q=np.load(f'{RUNS}/ieq_{l}.npz'); w=(t>1)&(q['tilt']>-4)
    return m,round(np.sqrt((e**2).mean()),2),[round(np.sqrt(((a-q[k])[w]**2).mean()),2) for a,k in ((lo,'low'),(hi,'high'))]
J=[(n+' '+m,l,p) for m,l in [('music_warm','dolby_mw'),('movie_balanced','dolby_movie')] for n,p in [('2.1.0',lambda x,m=m:run(MAP['dolby_'+m],x)),('new',lambda x,m=m:play(C[m][0],x))]]
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(job,J): print(r[0],'level-jump recording rms',r[1],'tone recording rms low/high',r[2])
