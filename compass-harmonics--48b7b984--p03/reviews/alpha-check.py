"""Direction probabilities from a lattice walk; randomize on the next null shell."""
from collections import defaultdict
from fractions import Fraction as F
def laws(n,prob):
    states={(0,0,0):F(1)}
    for _ in range(n):
        more=defaultdict(F)
        for (x,y,a),p in states.items():
            for (dx,dy,da),q in zip([(1,0,1),(0,1,-1),(-1,0,1),(0,-1,-1)],prob):
                more[x+dx,y+dy,a+da]+=p*q
        states=more
    laws=[defaultdict(F),defaultdict(F)]
    for (x,y,a),p in states.items():
        laws[0][x*x+y*y]+=p
        laws[1][abs(a)]+=p
    return laws
null=laws(12,[F(1,4)]*4)
for q in (F(1,2),F(3,4),F(7,8),F(1)):
    alt=laws(12,[F(3,4)*q,F(1,8),F(3,4)*(1-q),F(1,8)])
    vals=[]
    for u,v in zip(null,alt):
        spent=power=F()
        for score in sorted(u,reverse=True):
            if spent+u[score]>F(1,20):
                frac=(F(1,20)-spent)/u[score]
                vals.append((float(spent),float(power),score,float(frac),float(power+frac*v[score])))
                break
            power+=v[score]; spent+=u[score]
    print(q,vals)
