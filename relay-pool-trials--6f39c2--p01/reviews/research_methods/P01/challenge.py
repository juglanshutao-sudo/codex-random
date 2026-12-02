# Independent exhaustive state/partition oracle, with exact rational weights.
import itertools,sys
from fractions import Fraction as F
sys.path.insert(0,sys.argv[1])
import relay
def parts(n,k):
    if n==0:
        yield ()
    for first in range(1,min(n,k)+1):
        for rest in parts(n-first,k):
            yield (first,)+rest
def mass(bits,p,r):
    v=p if bits[0] else 1-p
    trans01=p*(1-r)
    trans10=(1-p)*(1-r)
    for a,b in zip(bits,bits[1:]):
        v*=((1-trans01,trans01),(trans10,1-trans10))[a][b]
    return v
def charged(bits,groups):
    i=charge=0
    for k in groups:
        charge+=1+k*(k>1 and any(bits[i:i+k]))
        i+=k
    return charge
cases=all_plans=all_states=0
for p,r in [(F(1,4),F(2,3)),(F(7,8),F(4,5)),(F(1,5),F(1)),(F(1,1),F(0))]:
    n,k=8,5
    weights=[(s,mass(s,p,r)) for s in itertools.product((0,1), repeat=n)]
    assert sum(w for _,w in weights)==1
    exact={a:sum(w*charged(s,a) for s,w in weights) for a in parts(n,k)}
    pick=tuple(relay.plan_batch(n,k,float(p),float(r)))
    assert exact[pick]==min(exact.values())
    assert max(abs(float(v)-relay.expected(a,float(p),float(r))) for a,v in exact.items())<1e-12
    print('p rho partitions states optimum',p,r,len(exact),len(weights),exact[pick])
    cases+=1
    all_plans+=len(exact)
    all_states+=len(exact)*len(weights)
print('checked',cases,all_plans,all_states)
