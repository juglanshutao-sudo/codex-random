"""Compare CLI traces to per-relay integration; find equal-M, unequal-memory histories."""
import csv
import json
import subprocess
import sys
import tempfile
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path

root=Path(sys.argv[1]).resolve()
def run(folder,name,thresholds,drive):
    input_file=folder/(name+'.json')
    data={'relays':[dict(id=f'r{i}',beta=str(b),alpha=str(a),weight=str(w)) for i,(b,a,w) in enumerate(thresholds)],
          'drive':list(map(str,drive))}
    input_file.write_text(json.dumps(data))
    subprocess.run([sys.executable,'-B',str(root/'relay.py'),str(input_file),str(folder/name)],check=True,capture_output=True)
    with (folder/name/'endpoints.csv').open() as f: return list(csv.DictReader(f))
def independent(thresholds,drive,rows):
    # Integrate the antiderivative of each individual rectangular relay segment separately.
    bits=[False]*len(thresholds)
    integral=Q(0)
    for idx,(lo,hi) in enumerate(zip([drive[0]]+drive[:-1],drive)):
        for j,(beta,alpha,w) in enumerate(thresholds):
            m=w if bits[j] else -w
            cross=(lo<alpha<=hi and not bits[j]) or (hi<=beta<lo and bits[j])
            if cross:
                h=beta if bits[j] else alpha
                integral+=m*((h-lo)-(hi-h))
                bits[j]=not bits[j]
            else: integral+=m*(hi-lo)
        row=rows[idx]
        assert row['bits']==''.join('1' if b else '0' for b in bits)==row['replay']
        assert sum((w if s else -w) for (_,_,w),s in zip(thresholds,bits))==Q(row['M'])
        assert integral==Q(row['integral'])
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    relays=[(0,4,1),(1,3,1)]
    for name,drive in [('narrow',[-1,3,2,3]),('wide',[-1,4,1,2,3])]:
        rows=run(folder,name,relays,drive)
        independent(relays,drive,rows)
        for row in rows[-2:]:
            print(name,'H',row['field'],'bits',row['bits'],'M',row['M'],'major_midpoint',row['baseline'])
    relays=[(Q(-1,2),Q(3),Q(3,2)),(0,2,Q(1,3)),(1,2,Q(7,4))]
    drive=[-2,4,-1,3,0,2,Q(1,2),2,0,3,-1,4,4,-2]
    rows=run(folder,'full',relays,drive)
    independent(relays,drive,rows)
    transformed=[(2*b+5,2*a+5,3*w) for b,a,w in relays]
    scaled=run(folder,'mapped',transformed,[2*h+5 for h in drive])
    independent(transformed,[2*h+5 for h in drive],scaled)
    for before,after in zip(rows,scaled):
        assert after['bits']==before['bits'] and Q(after['M'])==3*Q(before['M'])
        assert Q(after['integral'])==6*Q(before['integral'])
    print('unequal rational weights, repeated thresholds, pauses, nested returns: endpoints',len(rows))
    print('integral original',rows[-1]['integral'],'mapped',scaled[-1]['integral'],'factor 6')
