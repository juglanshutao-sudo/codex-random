"""Two-reflection inverse check, independent of the production fitter."""
from math import asin, cos, degrees, radians, sqrt

# Reference a and lambda in nm, radius in mm. Positive displacement is below axis.
a, wavelength, radius = 0.5431109, 0.15405929, 217
for norms in [(3, 43), (3, 8), (3, 3)]:
    angles = [asin(wavelength * sqrt(n) / (2 * a)) for n in norms]
    factors = [degrees(-2 * cos(t) / radius) for t in angles]
    deltas = [0.037 + 0.11 * f for f in factors]
    if factors[0] == factors[1]:
        print(norms, "rank deficient")
        continue
    height = (deltas[0] - deltas[1]) / (factors[0] - factors[1])
    zero = deltas[0] - height * factors[0]
    print(norms, "zero_deg %.6f height_mm %.6f" % (zero, height),
          "height sigma for independent 0.002 deg errors %.6f" %
          (sqrt(2) * 0.002 / abs(factors[0] - factors[1])))
