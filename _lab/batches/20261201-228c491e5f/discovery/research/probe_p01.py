"""A plane slices a marked homogeneous collection. One seed, two known radii."""
import json
import math
import random

small, large, target = 1.0, 2.0, 0.25
rng = random.Random(8814)
profiles = []
large_intersections = 0
for _ in range(30000):
    radius = large if rng.random() < target else small
    distance = rng.uniform(0, large)
    if distance < radius:
        profiles.append(math.sqrt(radius ** 2 - distance ** 2))
        large_intersections += radius == large
tail = sum(r > small for r in profiles) / len(profiles)
hit_fraction = tail / math.sqrt(1 - (small / large) ** 2)
unbiased = small * hit_fraction / (large * (1 - hit_fraction) + small * hit_fraction)
print(json.dumps({"seed": 8814, "candidate_centers": 30000, "intersections": len(profiles),
                  "true_volume_number_fraction": target, "observed_large_hit_fraction": large_intersections / len(profiles),
                  "naive_large_profile_fraction": tail, "two_effects_corrected_fraction": unbiased}, indent=2))
