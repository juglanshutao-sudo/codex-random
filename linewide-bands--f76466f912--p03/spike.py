"""V0: capture analytical constants and one coarse-grid failure."""
from scipy.stats import f, t
from math import atan, cos, hypot, sin

df = 10
point = t.ppf(.975, df)
wh = (2*f.ppf(.95, 2, df))**.5
print("n=12 df=10 point WH whole-point whole-WH")
print(12, df, point, wh, f.cdf(point**2/2, 2, df), f.cdf(wh**2/2, 2, df))
# In standardized coordinates choose angle halfway between grid nodes.
theta = atan(1)/2
a, b = (point+.05)*cos(theta), (point+.05)*sin(theta)
def score(z):
    return abs(a+b*z)/hypot(1,z)
print("z=0,1 grid", score(0), score(1), "continuous", hypot(a,b), "witness z", b/a)
assert max(score(0),score(1)) < point < hypot(a,b)
