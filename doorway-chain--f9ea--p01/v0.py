"""A two-clique hand check on the gate-to-ordinary edge under uniform mass."""
from fractions import Fraction as Q
import json

m = 3
pi = Q(1, 2*m)
out = Q(1, m)
back = Q(1, m-1)
raw = [pi*out, pi*back]
adjusted = [pi*out*min(1, back/out), pi*back*min(1, out/back)]
assert raw[0] != raw[1] and adjusted[0] == adjusted[1]
print(json.dumps(dict(clique_size=m, gate_to_ordinary_and_reverse=list(map(str, [out,back])),
                      uncorrected_flows=list(map(str,raw)),
                      corrected_flows=list(map(str,adjusted))), indent=2))
