"""Two-node V0 reference, evaluated without numerical linear algebra."""
import json
from math import exp

c1, c2, g, h = 1, 4, 1, 1.25
rate = g * (1 / c1 + 1 / c2)
euler = [1 - h * g / c1, h * g / c2]
assert euler[0] < 0 and h < 2 / rate
assert c1 * euler[0] + c2 * euler[1] == 1
print(json.dumps(dict(forward_step=euler, spectral_limit=2 / rate,
                      positive_limit=c1 / g, energy_j=1,
                      backward_z4=1 / 5, exact_z4=exp(-4)), indent=2))
