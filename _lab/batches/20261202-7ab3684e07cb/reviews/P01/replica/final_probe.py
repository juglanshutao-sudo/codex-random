import csv, itertools, sys, subprocess, tempfile
from pathlib import Path
# Two groups of two symbols: enumerate all candidate source words consistent with observations.
def brute(layout, mask):
    maps={'contiguous':[0,1,2,3], 'round_robin':[0,2,1,3], 'shifted':[0,2,3,1]}
    # use all-zero transmitted word: linear code gives same unknown coordinates for all words.
    possible=[]
    for v in itertools.product((0,1),repeat=4):
        word=[v[i] for i in maps[layout]]+[v[0]^v[1],v[2]^v[3]]
        if all(val==0 or i in mask for i,val in enumerate(word)): possible.append(v)
    return sum(any(v[i] for v in possible) for i in range(4))
from functools import cache
brute=cache(brute)
with tempfile.TemporaryDirectory() as tmp:
    hits=0; regions=set(); seen=set()
    for width in (1,2,3,6):
        for distance in (width,width+1,13,27):
            p=subprocess.run([sys.executable,'loom.py','stream','--groups','2','--depth','2','--width',str(width),'--distance',str(distance),tmp],capture_output=True,text=True)
            assert p.returncode==0,p.stderr
            for row in csv.DictReader(open(Path(tmp)/'stream-phases.csv')):
                phase=int(row['phase'])
                mask=set(range(phase,phase+width))|set(range(phase+distance,phase+distance+width))
                frames={i//6 for i in mask}
                expected=sum(brute(row['layout'],frozenset(t%6 for t in mask if t//6==f)) for f in frames)
                assert int(row['unknown'])==expected and int(row['hit_frames'])==len(frames),(width,distance,row,expected)
                hits+=1;regions.add(len(frames));seen.add((width,distance))
    print('Whole-message ambiguity via candidate payloads:',hits,'rows;',len(seen),'settings; distinct touched-block counts',sorted(regions))
