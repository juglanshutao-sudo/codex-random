"""Three-slide feasibility experiment, run independently of the compiler."""
import json
from itertools import product

# Enumerate A's possible advance starts on a 10 ms grid. The preceding fade ends
# at t=0; A must be back at its gate before the following fade begins.
cases = []
for dark, travel in product((990, 1000, 1010), (1000,)):
    starts = [t for t in range(0, dark+1, 10) if t+travel <= dark]
    cases.append(dict(dark_ms=dark, travel_ms=travel, possible_starts_ms=starts))
assert [len(row["possible_starts_ms"]) for row in cases] == [0, 1, 2]

# At a 50% crossfade, superimpose the RADIANCE of black and white; encode the
# result as sRGB. Mixing encoded samples directly produces a darker gray.
srgb_midpoint = round(255 * (1.055 * 0.5 ** (1/2.4) - 0.055))
assert srgb_midpoint == 188
print(json.dumps(dict(cases=cases, sRGB_midpoint=srgb_midpoint), indent=2))
