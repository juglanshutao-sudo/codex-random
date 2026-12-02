import copy, itertools, json, random, sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from checker import verify
from solver import solve
from problem import read
def cube_mask(c):
    return sum(1 << k for k,x in enumerate(itertools.product('01',repeat=len(c))) if all(i=='-' or i==j for i,j in zip(c,x)))
def cube_pool(n):
    return [(cube,cube_mask(cube)) for cube in itertools.product('01-',repeat=n)]
pool3,pool4=cube_pool(3),cube_pool(4)
def ground(pool, src):
    # Maximum subcubes by strict superset of minterm sets; exhaustive power set.
    on=sum(1<<x for x in src['on']); dc=sum(1<<x for x in src.get('dc',[]))
    valid=[(c,m) for c,m in pool if m&on and m&~(on|dc)==0]
    primes=[(tuple(c),m) for c,m in valid if not any(m != other and m & other == m for _,other in valid)]
    base=src.get('term_cost',1)
    costs=[base+sum(src.get('literal_costs',{}).get(name,[1,1])[int(v)] for name,v in zip(src['variables'],c) if v!='-') for c,m in primes]
    low=None; ways=0
    for flags in itertools.product([False,True],repeat=len(primes)):
        charge=0; covered=0
        for i,flag in enumerate(flags):
            if flag:
                charge+=costs[i]; covered|=primes[i][1]
        if covered&on != on: continue
        if low is None or charge < low: low=charge; ways=1
        elif charge==low: ways+=1
    return low, ways
def case(pool,p):
    z=solve(p); ans=verify(p,z)
    assert ans==ground(pool,p)
    return ans
rng=random.Random(110213)
for n,tables,pool in [(3,itertools.product('01-',repeat=8),pool3),(4,[rng.choices('01-',k=16) for _ in range(256)],pool4)]:
    cnt=0; maxways=0
    for table in tables:
        names=list('ABCD')[:n]
        p={'variables':names,'on':[i for i,x in enumerate(table) if x=='1'],'dc':[i for i,x in enumerate(table) if x=='-'],'term_cost':rng.randint(1,4),'literal_costs':{name:[rng.randint(1,4),rng.randint(1,4)] for name in names}}
        answer=case(pool,p); maxways=max(maxways,answer[1]); cnt+=1
    print(f'{cnt} {n}-input partial tables independently verified, largest tie {maxways}')
p=read(root/'examples/sopform.json'); certificate=read(root/'evidence/sopform.proof.json')
def reject(label,z):
    try: verify(p,z)
    except ValueError: return
    raise AssertionError(label)
nmut=0
for i,row in enumerate(certificate['states']):
    for index in range(4):
        z=copy.deepcopy(certificate); val=z['states'][i][index]; z['states'][i][index]=(val+1 if val is not None else 1); reject((i,index),z); nmut+=1
for field,bad in [('optimum',6.0),('count',True),('witnesses',[['00--','--11'],['--11','00--']]),('witnesses',[['0001','--11'],['0--1','--11']]),('states',[])]:
    reject(field,{**certificate,field:bad}); nmut+=1
print(f'{nmut} false certificates rejected')
names=list('ABCD'); maximum=10**6
p={'variables':names,'on':[i for i in range(16) if i.bit_count()%2],'term_cost':maximum,'literal_costs':{n:[maximum,maximum] for n in names}}
print('parity at maximum weights', case(pool4,p))
