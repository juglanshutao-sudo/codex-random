"""Run from project root with python -m tests.v0_probe."""
import numpy as np
from constraint_rig.chart import reference

for sign in (-1,1):
    data=reference((0,0),(1.4,0),(.6,1.15,1),(1,1.6),.8,.4,sign,
                   lambda t: np.array([0,-9.81,0,-1.6*9.81]),[0,.4])
    print(sign, "endpoint", data[-1,:4])
