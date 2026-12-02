from collections import Counter
from itertools import combinations,product
from pathlib import Path
import random,sys
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from solver import solve
from participation import participation
rng=random.Random(292122)
role_counts=Counter()
for n in (3,4):
 words=[(''.join(c),{i for i,s in enumerate(product('01',repeat=n)) if all(a=='-' or a==b for a,b in zip(c,s))}) for c in product('01-', repeat=n)]
 tables=product('x01',repeat=8) if n==3 else [rng.choices('x01',k=16) for _ in range(512)]
 count=checked=most=0
 for table in tables:
  names=list('ABCD')[:n]; on={i for i,b in enumerate(table) if b=='1'}; off={i for i,b in enumerate(table) if b=='0'}; dc=set(range(2**n))-on-off
  weights={v:[rng.randrange(1,5),rng.randrange(1,5)] for v in names}; base=rng.randrange(1,4)
  p={'variables':names,'on':sorted(on),'dc':sorted(dc),'term_cost':base,'literal_costs':weights}
  valid=[(c,m) for c,m in words if m&on and not m&off]; primes={c:m&on for c,m in valid if not any(m<o for _,o in valid)}
  cost=lambda c:base+sum(weights[name][int(b)] for name,b in zip(names,c) if b!='-')
  winners=[]; best=None
  for k in range(len(primes)+1):
   for subset in combinations(primes,k):
    if not on<=set().union(*(primes[c] for c in subset)): continue
    z=sum(cost(c) for c in subset)
    if best is None or z<best:best=z;winners=[subset]
    elif z==best:winners.append(subset)
  cert=solve(p); profile=participation(p,cert)
  assert cert['optimum']==best and cert['count']==len(winners) and {r['cube'] for r in profile}==set(primes)
  for r in profile:
   c=r['cube']; hits=sum(c in w for w in winners); exclusive=primes[c]-set().union(*(m for x,m in primes.items() if x!=c))
   role='row-essential' if exclusive else 'cost-forced' if hits==len(winners) else 'alternative' if hits else 'unused'
   assert (hits,sorted(exclusive),role)==(r['uses'],r['exclusive_rows'],r['role'])
   checked+=1; role_counts[role]+=1
  most=max(most,len(winners));count+=1
 print(n,count,checked,most)
print('roles',dict(role_counts))
