"""Finite-sample conservative rate interval for exogenous stocks and IID Poisson demand."""
from scipy.special import betaincinv, gammaincinv, gammainccinv


def rate_interval(threshold, successes, trials):
    """Invert Clopper-Pearson bounds on P(D>=threshold)."""
    if trials == 0:
        return dict(level=0.95, threshold=None, successes=0, trials=0, lower=0.0, upper=None)
    failures = trials - successes
    lower = 0.0
    upper = None
    if successes:
        lower_p = betaincinv(successes, failures + 1, 0.025)
        lower = float(gammaincinv(threshold, lower_p))
    if failures:
        # Invert the small failure probability directly, preserving precision.
        lower_q = betaincinv(failures, successes + 1, 0.025)
        upper = float(gammainccinv(threshold, lower_q))
    return dict(level=0.95, threshold=threshold, successes=successes, trials=trials,
                lower=lower, upper=upper)
