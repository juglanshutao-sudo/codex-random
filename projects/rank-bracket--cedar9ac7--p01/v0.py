"""Single-edge analytical oracle. No simulation results are used here."""
import math
from scipy.optimize import brentq

# Three wins and no losses, symmetric scores (+s,-s), lambda=1.
s = brentq(lambda x: x - 3 / (1 + math.exp(2*x)), 0, 3)
print(f"two-player ridge optimum = ({s:+.12f}, {-s:+.12f})")
assert abs(s - 0.6462698010514261) < 1e-10
