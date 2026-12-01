"""V0. Read the forward projections of four analytic examples."""
import json
import numpy as np
from solver import solve

cases = [
    ('feasible', [[1,0,0],[0,.5,.5]], [.25,.75], [1,1,1]),
    ('red fixed at zero', [[1,0,0],[0,.5,.5]], [1,0], [0,1,1]),
    ('identical filters', [[1,0,0],[1,0,0]], [0,1], [1,1,1]),
    ('crossed leakage', [[.8,.2,0],[.2,.8,0]], [1,0], [1,1,1]),
]
results=[]
for name, rows, target, high in cases:
    matrix=np.array(rows)
    rgb=solve(np.array([target]),matrix,np.zeros(3),np.array(high))[0]
    projected=matrix@rgb
    results.append(dict(case=name,target=target,linear_rgb=rgb.tolist(),
                        projected=projected.tolist(),sse=float(np.sum((projected-target)**2))))
print(json.dumps(results,indent=2))
