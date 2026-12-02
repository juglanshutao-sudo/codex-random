"""V0 arithmetic oracle for local drift and quantization. No production imports."""
from fractions import Fraction as F
import json

# A reconformed scene gains 600 ms by the 2 s clap, then loses 200 ms by 4 s.
pairs = [(0, 0), (2000, 2600), (4000, 3800)]
def local(t):
    a, b = pairs[:2] if t <= 2000 else pairs[1:]
    return a[1] + F((t-a[0])*(b[1]-a[1]), b[0]-a[0])

cross = [local(x) for x in (1500, 2500)]
one_line = F(2000*3800,4000)
endpoints = [F(x,4) for x in (5, 6, 7)]
half_up = lambda x: int(x + F(1,2))
print(json.dumps({
    "clap_ms": [2000, 2600], "two_outer_anchors_predict_ms": int(one_line),
    "global_error_at_clap_ms": int(one_line - local(2000)),
    "crossing_source_ms": [1500,2500], "crossing_mapped_ms": [int(x) for x in cross],
    "compression_source_ms": [5,6,7], "compression_exact_ms": list(map(str,endpoints)),
    "compression_rounded_ms": list(map(half_up,endpoints)),
    "collapsed_interval_ms": [6,7]
},indent=2))
