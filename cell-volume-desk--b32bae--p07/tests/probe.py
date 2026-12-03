"""V0. Run with Gemmi 0.7.3, independent of the application."""
import json
import math
import gemmi

axes = [7.1, 8.2, 9.3, 75., 82., 103.]
def volume(p):
    a, b, c, *angles = p
    x, y, z = map(lambda a: math.cos(math.radians(a)), angles)
    return a*b*c*math.sqrt(1 + 2*x*y*z-x*x-y*y-z*z)

def central(i):
    low, high = axes[:], axes[:]
    low[i] -= 1e-4
    high[i] += 1e-4
    return (volume(high)-volume(low))/2e-4

result = dict(gemmi=gemmi.__version__, triclinic=axes,
              gemmi_volume=gemmi.UnitCell(*axes).volume, determinant_volume=volume(axes),
              central_derivatives=[central(i) for i in range(6)],
              cube_single_edge_su=3*10**2*0.02, cube_independent_su=math.sqrt(3)*10**2*.02)
assert abs(result['gemmi_volume'] - result['determinant_volume']) < 1e-10
print(json.dumps(result, indent=2))
