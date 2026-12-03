"""Compare a two-port analytic solution to LP and extend the 32-iteration sweep."""
import numpy as np
from transport import Clouds, exact, make_clouds, solve

for dimension in (1,2):
    x = np.zeros((2, dimension))
    x[1, 0] = 1
    for delta in (8e-11, -8e-11):
        a, b = np.array([.5+delta,.5-delta]), np.array([.5,.5])
        cloud = Clouds(x, a, x, b)
        cost = cloud.costs()[0][0]
        print('dimension/delta/returned/analytic', dimension, delta, exact(cloud,cost), abs(a[0]-b[0]))
ratios = (1,.1,.03,.01,.003,.001)
all_rows = []
for seed in range(301,307):
    cloud = make_clouds('unequal',2,seed)
    costs, scale = cloud.costs()
    c = costs[0]/scale
    truth = exact(cloud,costs[0])/scale
    excess = [solve(c,cloud.a,cloud.b,r,32,'log')['feasible_linear']-truth for r in ratios]
    print('seed/winner/excesses', seed, ratios[np.argmin(excess)], np.round(excess,6))
    all_rows.append(excess)
print('fresh medians',np.round(np.median(all_rows,axis=0),6))
