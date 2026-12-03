"""Test whether a residual-satisfying point must belong to a physical equilibrium branch."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from arch import Arch, newton, true_roots
print("rise/whole-span,target/peak,root_count,nearest_distance,Newton_status,branch,residual")
for ratio in (0.005, 0.025, 0.075, 0.15, 0.25):
    arch = Arch(ratio)
    peak = arch.load(arch.peak_x)
    for scale in (1-1e-12, 1., 1+1e-12, 1+1e-8):
        target = peak*scale
        roots = true_roots(arch, target)
        found = newton(arch, target, arch.peak_x)
        distance = min(abs(found['x']-x) for x in roots)
        print(f"{ratio},{scale:.12f},{len(roots)},{distance:.9g},{found['status']},{found['segment']},{found['residual']:.9g}")
