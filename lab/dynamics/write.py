"""Writes the finished modes: python3 write.py final.pkl [modes folder]"""
from final import *; import base64,shutil
OUT={'music_warm':('music-warm-dolby4','Music - Warm','Music','Warm'),'music_balanced':('music-balanced-dolby2','Music - Balanced','Music','Balanced'),'music_detailed':('music-detailed-dolby2','Music - Detailed','Music','Detailed'),
 'music_off':('music-off-dolby2','Music - Off','Music','Off'),'movie_balanced':('movie-dolby3','Movie - Balanced','Movie','Balanced')}
NOTE='Fitted to every Dolby recording of this mode together (levels, jumps, tone), see lab/dynamics. EQ and overall level from dolby_%s.'
def write(C,dest):
    for m,(c,eq) in C.items():
        d,name,p,t=OUT[m]; pre,g,v=c; os.makedirs(f'{dest}/{d}',exist_ok=True)
        json.dump({'name':name+' (matched to Dolby, dynamics 2)','dolby':{'profile':p,'ieq':t},'measured':'dolby-probe/runs/dolby_'+m,'leveler':{'memleveler':v[0][1]},'regulator':v[1][1],'notes':NOTE%m},open(f'{dest}/{d}/mode.json','w'),indent=1,ensure_ascii=False)
        with open(f'{dest}/{d}/mode.txt','w',newline='\n') as f:
            f.write(f'# {name}: matched to Dolby, dynamics 2. Made by lab/dynamics/write.py; do not edit by hand.\nPreamp: {pre:g} dB\n{g}\n')
            for a,s in v:
                f.write(f'# {"MemLeveler" if "Mem" in a else "LSP"}: {s}\nVSTPlugin: Library "%VST%\\{a}" ChunkData "{base64.b64encode(s.encode()).decode()}"\n')
        x=[float(q.split()[1]) for q in g.split(':')[1].split(';')]; print(d,'curve spans',round(max(x)-min(x),1),'longest settings',max(len(s) for _,s in v))
if __name__=='__main__': write(pickle.load(open(sys.argv[1],'rb')),sys.argv[2] if len(sys.argv)>2 else MODES)
