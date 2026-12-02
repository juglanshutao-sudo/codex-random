import bisect,csv,collections,json,math,statistics,random,sys
from pathlib import Path
from fractions import Fraction as F
p=Path(sys.argv[1]).resolve(); sys.path.insert(0,str(p))
from study import generate,seed_for
from gauge import PaneSampler
edge=Path(sys.argv[2]); exp=Path(sys.argv[3])
# Independently reconstruct requested cut, sorted exact value and tie interval from input.
prev_gen=prev_q=None
primary=collections.defaultdict(list)
count=0
for r in csv.DictReader((exp/'trace.csv').open()):
 gen=(r['workload'],int(r['seed']))
 if gen!=prev_gen:
    values=list(generate(*gen));prev_gen=gen;prev_q=None
 end,w,level=int(r['end']),int(r['width']),int(r['percent'])
 q=(end,w)
 if q!=prev_q: seq=sorted(values[end-w:end]);prev_q=q
 rank=math.ceil(F(w*level,100)); est=float(r['estimate'])
 assert float(r['exact'])==seq[rank-1]
 l=bisect.bisect_left(seq,est)+1; h=bisect.bisect_right(seq,est)
 assert h>=l and float(r['rank_error'])==max(l-rank,rank-h,0)/w
 count+=1
 if gen[0] in ('sawtooth','switch37') and r['budget']=='8' and r['method'] in ('stratified','pooled'):
    primary[gen[0],gen[1],r['method']].append(float(r['rank_error']))
pairs=[]
for seed in range(24):
 pairs.append(tuple(statistics.mean(statistics.mean(primary[w,seed,m]) for w in ['sawtooth','switch37']) for m in ['stratified','pooled']))
rng=random.Random(seed_for('bootstrap'))
def ratio(s): return sum(x for x,y in s)/sum(y for x,y in s)
boot=[ratio(rng.choices(pairs,k=24)) for _ in range(4000)]
q=statistics.quantiles(boot,n=1000,method='inclusive')
print('reopened and checked',count,'fresh estimates; ratio / interval',ratio(pairs),q[24],q[974])
c=0
for method in ['pooled','stratified','periodic']:
 for pane,bud,horizon in [(3,3,1),(12,3,5),(12,3,19),(18,6,37),(128,8,2048)]:
    sim=PaneSampler(method,pane,bud,horizon,48)
    for i in range(min(horizon*3+pane,6000)):
        sim.add(i)
        assert sim.held==sum(len(b.slots) for b in sim.blocks)
        assert sim.held<=((horizon-1+pane-1)//pane+1)*bud
        for w in set((1,min(horizon,i+1),min(1+i,2+(i%(horizon or 1)),horizon))):
            assert all(i+1-w<=v<=i for v,_ in sim.active(w))
        c+=1
print('occupancy and suffix expiration checked after',c,'appends')
s=PaneSampler('pooled',12,3,16,seed_for('sample','pooled',0,3))
for r in csv.DictReader(edge.open()): s.add(int(r['value']))
slots=sorted((v,F(b.seen,len(b.slots))) for b in s.blocks for t,v in b.slots if t>=s.end-16)
total=sum(w for _,w in slots);accum=0
for v,w in slots:
 accum+=w
 if 4*accum>=3*total: break
print('edge slots',slots,'total',total,'cumulative',accum,'first crossing',v)
