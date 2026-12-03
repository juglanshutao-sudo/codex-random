"""V0. Independent arithmetic with exact rational inputs from three NRCS PDFs."""
from fractions import Fraction as F

for name, purity, germ in [
    ("western wheatgrass", "47.67", 90),
    ("sideoats grama", "14.25", 86),
    ("green needlegrass", "8.28", 74),
    ("blue grama", "7.66", 80),
]:
    mass = F("816.5") * F(purity) * germ / 10000
    print(name, mass, f"{float(mass):.7f}", "lb PLS; published rounded", round(mass))
radish = F(96 * 74, 10000)
print("radish fraction", radish, float(radish), "1000 lb target, ceil bulk", -(-1000 // radish))
for hard in [0, 10]:
    rate = F("65.8") * (80 + hard) / 10000
    print("alfalfa hard counted", hard, "percent ->", float(rate * 100), "% PLS; 7 lb target from", round(float(7 / rate), 3), "lb bulk")
