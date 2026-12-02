"""Profile R by optimizing the nuisance boundary resistance on the physical half-line."""
from functools import lru_cache
import numpy as np
from scipy.optimize import minimize_scalar, brentq
from v0 import plateau

CUT = 3.841458820694124
UNIT = "m²·K/W"


def diagnose(c, model, probes, y, q, stage, side):
    sigma = c["sigma_K"]
    cap = c["R_search_max"]
    steady = stage == "plateau"
    baseline = plateau(c, probes, 0., 0., q)
    up = np.asarray(probes) < c["thickness_m"][0]

    def predict(r,b):
        if steady:
            return baseline+q*(r*up+b)
        return model.response(r,b,q)

    def cost(r,b):
        return float(np.sum(np.square((y-predict(r,b))/sigma)))

    @lru_cache(maxsize=512)
    def profile(r):
        if steady:
            b = max(0., float(np.mean(y-baseline-q*r*up)/q))
            return cost(r,b), b
        # Expand the nuisance window if a better fit is still toward its edge.
        ceiling = max(cap, float(np.max(np.abs(y)))/q*2, 0.001)
        for _ in range(12):
            opt = minimize_scalar(lambda b: cost(r,b), bounds=(0,ceiling),
                                  method="bounded", options={"xatol":1e-10})
            if opt.x < 0.98*ceiling:
                return min((opt.fun,opt.x),(cost(r,0.),0.))
            ceiling *= 2
        raise ValueError("No finite B minimum resolved; extend the observation window")

    ridge = steady and side == "same"
    if ridge:
        r_fit = 0.
    else:
        opt = minimize_scalar(lambda r: profile(r)[0], bounds=(0,cap),
                              method="bounded", options={"xatol":1e-10})
        _, r_fit = min((opt.fun,opt.x),(profile(0.)[0],0.),(profile(cap)[0],cap))
    minimum, b_fit = profile(r_fit)

    def exceed(r):
        return profile(r)[0]-minimum-CUT

    lower_cross = exceed(0.) > 0
    upper_cross = exceed(cap) > 0
    low = brentq(exceed,0.,r_fit) if lower_cross else 0.
    high = brentq(exceed,r_fit,cap) if upper_cross else cap
    closed = bool(lower_cross and upper_cross)
    out = dict(R_fit_m2K_W=None if ridge else r_fit, B_fit_m2K_W=None if ridge else b_fit,
               R_plus_B_fit_m2K_W=b_fit if ridge else None,
               low_m2K_W=low, high_m2K_W=high,
               lower_kind="threshold" if lower_cross else "physical_zero",
               upper_kind="threshold" if upper_cross else "search_cap",
               finite_endpoints=int(closed), width_m2K_W=high-low if closed else None,
               minimum_chi2=minimum)
    return out, profile, cost
