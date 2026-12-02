import csv,gzip,math,itertools,statistics,collections,sys
from pathlib import Path
from fractions import Fraction as F
p=Path(sys.argv[1]).resolve()/'evidence/resonance'
def load(name):
 path=p/name
 with (gzip.open(path,'rt') if name.endswith('.gz') else path.open()) as f: yield from csv.DictReader(f)
raw=collections.defaultdict(lambda:[0,0]);fixed=set()
for r in load('queries.csv.gz'):
 s,period,k,origin=[int(r[x]) for x in ['seed','period','initial_phase','origin']]
 width,end,q=[int(r[x]) for x in ['width','end','percent']]
 if r['policy']=='fixed':
  # Arithmetic progression of block indices and closed-form count of residues
  # appearing below/tied with a candidate value, avoiding sorting every window.
  startb=(end-width-k+15)//16;stopb=(end-1-k)//16
  length=stopb-startb+1; seq=[(16*j+k+origin)%period for j in range(startb,stopb+1)]
  assert length==int(r['active']) and len(set(seq))==int(r['distinct'])
  v=sorted(seq)[(q*length+99)//100-1]
  assert int(r['estimate'])==v
  if width==2048: assert int(r['distinct'])==period//math.gcd(16,period)
  # Multiset in a full suffix is cycles of 0..P-1 plus one partial cycle.
  cycles,remaining=divmod(width,period);tail=[(end-width+origin+j)%period for j in range(remaining)]
  lo=1+cycles*v+sum(x<v for x in tail); hi=cycles*(v+1)+sum(x<=v for x in tail)
  rank=(q*width+99)//100
  assert max(lo-rank,rank-hi,0)/width==float(r['rank_error'])
  fixed.add((s,period,k,end,width,q))
 a=raw[s,period,r['policy']];a[0]+=float(r['rank_error']);a[1]+=1
def gap(s,t):
 (a,x),(b,y)=[raw[s,t,m] for m in ('fixed','reset')];return a/x-b/y
cs=[]
for r in load('contrasts.csv'):
 s=int(r['seed'])
 c=statistics.mean(gap(s,t) for t in [32,48,64])-statistics.mean(gap(s,t) for t in [15,17,31,33])
 assert abs(c-float(r['contrast']))<1e-12
 cs.append(c)
print(len(fixed),'independent fixed-policy queries and',len(cs),'whole-seed held-out contrasts; mean contrast',statistics.mean(cs))
