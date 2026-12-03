from fractions import Fraction as F
import itertools, random, sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from tariffs import envelope,at_fee
rng=random.Random(731);checks=points=ties=0
# 2x3: choose the entire first row, second row then forced by demand.
for _ in range(72):
    demand=[rng.randrange(4) for _ in range(3)];mass=sum(demand)
    a=rng.randrange(mass+1);supply=[a,mass-a]
    cost=[[rng.randrange(-6,7) for _ in range(3)] for _ in range(2)]
    row,col=rng.randrange(2),rng.randrange(3)
    feasible=[]
    for r in itertools.product(*(range(d+1) for d in demand)):
        if sum(r)!=a:continue
        plan=[r,[d-v for d,v in zip(demand,r)]]
        feasible.append((plan[row][col],sum(v*c for rr,cc in zip(plan,cost) for v,c in zip(rr,cc))))
    report=envelope(cost,supply,demand,row,col)
    xs={F(0),F(211,13)}
    for (a0,b0),(a1,b1) in itertools.combinations(feasible,2):
        if a0!=a1:
            x=F(b0-b1,a1-a0)
            if x>=0:xs.add(x)
    bounds=sorted(xs);xs.update((p+q)/2 for p,q in zip(bounds,bounds[1:]));xs.add(max(xs)+1)
    for fee in xs:
        z=at_fee(report,fee);vals=[a*fee+b for a,b in feasible];minimum=min(vals)
        assert z['optimum_cost']==minimum and z['equal_best_tables']==vals.count(minimum)
        assert z['volumes']==sorted({a for val,(a,b) in zip(vals,feasible) if val==minimum})
        ties+=vals.count(minimum)>1;points+=1
    checks+=1
print('Two-row integer cartesian oracle: cases',checks,'pair intersections, midpoints, right tail',points,'ties',ties)
