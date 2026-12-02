"""Construct a level, inextensible catenary, invert one sag measurement."""
import json
import math

rows = []
for x in (0.18, 0.65, 1.0):
    # span L=1, unit weight w=1, known x=wL/(2H).
    truth = 1 / (2*x)
    sag = 2 * truth * math.sinh(x / 2) ** 2
    approximation = 1 / (8*sag)
    rows.append({"shape_parameter": x, "sag_span": sag, "true_horizontal_tension": truth,
                 "parabolic_estimate": approximation, "relative_bias": approximation / truth - 1})
print(json.dumps(rows, indent=2))
