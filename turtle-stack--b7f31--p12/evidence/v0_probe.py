"""Stand-alone signed matrix oracle. Run from project root with python -m evidence.v0_probe."""
from affine import concat, point, transform
from fontTools.misc.transform import Transform
import fontTools

parent = concat(transform("translate", [30, 40]), transform("rotate", [90]))
child = concat(parent, transform("scale", [-2, 3]))
oracle = Transform().translate(30, 40).rotate(3.141592653589793 / 2).scale(-2, 3)
print("fontTools", fontTools.__version__)
for xy in [(0, 0), (2, 3), (-8, 1)]:
    expected = oracle.transformPoint(xy)
    found = point(child, *xy)
    assert all(abs(a-b) < 1e-12 for a,b in zip(expected, found))
    print("local", xy, "device", found, "reference", expected)
assert point(parent, 2, 3) == [27, 42]
print("restored parent", point(parent, 2, 3))
