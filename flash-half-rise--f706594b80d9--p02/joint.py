"""Estimate the recorder's pulse onset and slab diffusivity from one transient."""
import numpy as np
from scipy.optimize import least_squares

from inverse import FO_HALF, box, normalize


def fit_clock(t, y, thickness, width, fixed_alpha):
    """fixed_alpha initializes the optimizer; it is the fixed-clock estimate."""
    norm = normalize(t, y)
    dt = np.min(np.diff(t))
    scale = max(dt, -t[0]/2)
    low_rate = FO_HALF / (10*t[-1])
    high_rate = 10*FO_HALF / dt
    start_rate = fixed_alpha/thickness**2
    if not np.isfinite(start_rate) or start_rate <= 0:
        start_rate = np.sqrt(low_rate*high_rate)
    lower = np.array([np.log(low_rate), t[0]/scale])
    upper = np.array([np.log(high_rate), t[-1]/scale])
    start = np.clip([np.log(start_rate), 0.], lower, upper)

    def residual(parameters):
        rate, shift = np.exp(parameters[0]), parameters[1]*scale
        return box((t-shift)*rate, width*rate) - norm

    fit = least_squares(residual, start, bounds=(lower, upper), max_nfev=160,
                        ftol=1e-10, xtol=1e-10, gtol=1e-10)
    empty = dict(alpha_mm2_s=None, offset_s=None, sensitivity_cosine=None,
                 log_alpha_local_se=None, rise_samples=None)
    if not fit.success:
        return dict(empty, status="unresolved", reason="optimizer_failed")
    if np.any(fit.active_mask) or np.min(np.minimum(fit.x-lower, upper-fit.x)) < 1e-5:
        return dict(empty, status="unresolved", reason="search_bound")
    j = fit.jac
    _, singular, vt = np.linalg.svd(j, full_matrices=False)
    if singular[-1] <= np.finfo(float).eps*max(j.shape)*singular[0]:
        return dict(empty, status="unresolved", reason="rank_deficient")
    cosine = abs(np.dot(j[:,0], j[:,1])) / (np.linalg.norm(j[:,0])*np.linalg.norm(j[:,1]))
    rms = np.sqrt(np.sum(fit.fun**2)/(len(t)-2))
    se = rms * np.linalg.norm(vt[:,0]/singular)
    fitted = norm + fit.fun
    samples = int(np.count_nonzero((fitted >= .1) & (fitted <= .9)))
    reasons = []
    if samples < 3:
        reasons.append("under_sampled")
    if cosine > .995:
        reasons.append("correlated")
    if 1.96*se > np.log1p(.15):
        reasons.append("imprecise")
    return dict(alpha_mm2_s=float(np.exp(fit.x[0])*thickness**2),
                offset_s=float(fit.x[1]*scale), status="weak" if reasons else "resolved",
                reason=",".join(reasons), sensitivity_cosine=float(cosine),
                log_alpha_local_se=float(se), rise_samples=samples)

