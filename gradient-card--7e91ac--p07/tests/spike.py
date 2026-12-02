"""Prove that equal column counts alone can miss a weighted volume's bad vector."""
from math import hypot

bvals = [0, 995, 1007, 1990]
axes = [[0, 1, 0, 0], [0, 0, 0.6, 0], [0, 0, 0.8, 0.5]]
assert all(len(row) == len(bvals) for row in axes)
for volume, (bval, vector) in enumerate(zip(bvals, zip(*axes)), 1):
    print(f"volume={volume} b={bval} norm={hypot(*vector):.2f}")
assert hypot(*(axis[3] for axis in axes)) == 0.5
