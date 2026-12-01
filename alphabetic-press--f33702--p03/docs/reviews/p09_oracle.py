from fractions import Fraction
from functools import lru_cache
import csv,itertools,random,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from frames import book_for, inspect_book
from prefix import codes_for
@lru_cache(None)
def ordered(v):
    if len(v)==1:return 0
    return sum(v)+min(ordered(v[:i])+ordered(v[i:]) for i in range(1,len(v)))
def adjacent(v):
    @lru_cache(None)
    def merge(seq):
        if len(seq)==1:return 0
        return min(seq[i]+seq[i+1]+merge(seq[:i]+(seq[i]+seq[i+1],)+seq[i+2:]) for i in range(len(seq)-1))
    return merge(v)
def free(v):
    v=list(v)
    result=0
    while len(v)>1:
        v.sort(reverse=True)
        w=v.pop()+v.pop()
        result+=w;v.append(w)
    return result
def split(v):
    if len(v)==1:return 0
    i=min(range(1,len(v)),key=lambda i:abs(sum(v[:i])-sum(v[i:])))
    return sum(v)+split(v[:i])+split(v[i:])
rows=list(csv.DictReader(open('evidence/trials.csv')))
gaps=[];passed=[]
for r in rows:
    v=tuple(map(int,r['weights'].split())); costs=free(v),ordered(v),split(v)
    assert costs==tuple(int(r[k]) for k in ('huffman','optimal','greedy'))
    gap=Fraction(costs[2]-costs[1],sum(v));gaps.append(gap)
    if r['n']=='16' and r['family']=='harmonic' and r['order'].isdigit() and gap>=Fraction(1,50):passed.append(r['order'])
rng=random.Random(2501)
for _ in range(120):
    v=tuple(rng.randrange(1,250) for _ in range(rng.randrange(2,10)))
    assert adjacent(v)==sum(w*len(s) for w,s in zip(v,codes_for(v,'optimal')))
print('rows',len(rows),'max',max(gaps),'H2',passed,'adjacent-merge random verified',120)
print('H1',Fraction(ordered((1,)*7+(64,)+(1,)*8)-ordered((64,)+(1,)*15),79))
t=[['a',2],['b',1],['c',1],['d',3]]
b=book_for(t,'greedy');b['method']='optimal'
print('valid structure mislabeled optimal accepted',bool(inspect_book(b)),'bits',b['weighted_bits'],'optimum',book_for(t,'optimal')['weighted_bits'])
