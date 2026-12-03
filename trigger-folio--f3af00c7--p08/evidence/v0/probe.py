"""Probe the segment boundary and preceding digital sample before building the reader."""
from fractions import Fraction as F

# Trigger occurs 2.25 ms after start. Samples 1-3 at 1 kHz, 4-6 at 2 kHz.
nominal = [F(0)]
for rate in [1000, 1000, 2000, 2000, 2000]:
    nominal.append(nominal[-1] + F(1000, rate))
relative = [t - F(9, 4) for t in nominal]
assert relative == list(map(F, ["-2.25", "-1.25", "-.25", ".25", ".75", "1.25"]))
contact = [0, 0, 0, 1, 1, 0]
edges = [(i+1, contact[i-1], contact[i]) for i, t in enumerate(relative)
         if i and F(1, 4) <= t <= F(3, 4) and contact[i-1] != contact[i]]
assert edges == [(4, 0, 1)]
print("nominal trigger-relative ms:", *relative)
print("closed [.25,.75] ms window, detected transitions:", edges)
