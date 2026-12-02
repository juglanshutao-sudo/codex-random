"""V0: learn unlabelled bands and expose why relative posterior alone is insufficient."""
import math
import random
from mixture import fit, posterior

rng = random.Random(37)
calibration = [math.log(d) + rng.gauss(0, 0.018)
               for d, count in [(3.1, 13), (4.5, 105), (5.1, 52)]
               for _ in range(count)]
ll, components, steps = fit(calibration, 3)
print("centres_m_per_rev", [round(math.exp(m), 3) for m, _, _ in components])
print("log_likelihood", round(ll, 2), "iterations", steps)
for distance in (3.1, 4.8, 5.1, 10):
    p, _ = posterior(math.log(distance), components)
    j = p.index(max(p))
    z = abs(math.log(distance) - components[j][0]) / components[j][1]
    print(distance, "band", j + 1, "prob", round(p[j], 5), "distance_sd", round(z, 2))
