"""Exact enumeration of a two-atom law and prespecified low reporting limit."""
from fractions import Fraction
from math import comb
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(sys.argv[1]).resolve()/"src"))
from subgroup import low_limit_arm
from rkm import staircase
from rank_interval import rank_interval

# Each concentration is .5 or 1.5 with equal probability, so lower median=.5.
# Of 16 independent units exactly 8 receive limit 0 and the other 8 receive 2.
def covers(ci):
    lo,hi=ci["ci95"]
    return lo<=.5 and (hi is None or hi>.5 or hi==.5 and ci["upper_closed"])
prob={"full":Fraction(0),"low":Fraction(0)}; saved=[]
for lower_low in range(9):
    values=np.array([.5]*lower_low+[1.5]*(8-lower_low)+[2.]*8)
    seen=np.array([True]*8+[False]*8)
    limits=np.array([0.]*8+[2.]*8)
    weight=Fraction(comb(8,lower_low),2**8)
    full=rank_interval(staircase(values,seen),.5,0.)
    low=low_limit_arm(values,seen,limits,0.,.5,0.)["interval"]
    hits=[covers(i) for i in (full,low)]
    for k,y in zip(prob,hits):prob[k]+=y*weight
    saved.append(dict(low_value_count=lower_low,full=full["ci95"],low=low["ci95"],hits=hits))
print(json.dumps(dict(exact_coverage={k:str(v) for k,v in prob.items()},cases=saved),indent=2))
