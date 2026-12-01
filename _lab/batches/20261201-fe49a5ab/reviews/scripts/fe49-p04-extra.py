import csv, random, sys
from fractions import Fraction
from math import floor
sys.path.insert(0,sys.argv[1])
from tickcarry import Packet, trace
rows=list(csv.DictReader(open('/tmp/fe49-p04-independent.csv')))
assert len(rows)==336
print('continuous carry zero grid',sum(r['policy']=='carry' and r['clock']=='continuous' and int(r['peak_grid'])==0 for r in rows))
print('mixed 48000 independent',[(r['policy'],r['end_error'],r['offgrid_cuts']) for r in rows if (r['case'],r['rate'],r['clock'])==('mixed','48000','independent')])
tie_up=lambda x: floor(x+Fraction(1,2))
rng=random.Random(143)
checks=ties=0
for trial in range(200):
    rate=rng.choice([1,3,44100,48000,999983])
    packets=[Packet(rng.choice('ABB'),rng.randint(1,5),Fraction(rng.choice([2,5,11,24000,60000,1000003]),rng.choice([1,7,1001]))) for _ in range(12)]
    for policy,clock in [('carry','continuous'),('clip_reset','independent')]:
        cursor=Fraction()
        origin=0
        prev=None
        outputs=iter(trace(packets,rate,policy,clock))
        for p in packets:
            if clock=='independent' and prev!=p.clip:
                origin+=tie_up(cursor)
                cursor=Fraction()
            for frame in range(p.frames):
                cursor+=rate/p.fps
                endpoint=origin+tie_up(cursor)
                row=next(outputs)
                assert row['end']==endpoint and row['oracle']==endpoint
                ties+=int(cursor.denominator==2)
                checks+=1
            prev=p.clip
print('independent endpoint matches',checks,'half-integer ties',ties)
