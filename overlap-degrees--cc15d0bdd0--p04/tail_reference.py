"""Finite Gaussian quadratic-form CDF for selected Welch bins."""
import math

import numpy as np
from scipy import integrate, linalg, optimize, stats


def eigenvalues(window, hop, k, phi, length, rate):
    size = len(window)
    count = 1 + (length-size)//hop
    angles = 2*np.pi*k*np.arange(size)/size
    if k in (0, size//2):
        basis = np.atleast_2d(window*np.cos(angles))
        sided = 1
    else:
        basis = window*np.stack([np.cos(angles), np.sin(angles)])
        sided = 2
    rows = np.zeros((count*len(basis), length))
    for j in range(count):
        rows[j*len(basis):(j+1)*len(basis), j*hop:j*hop+size] = basis
    cov_rows = linalg.matmul_toeplitz(phi**np.arange(length), rows.T) if phi else rows.T
    gram = rows @ cov_rows
    weights = np.linalg.eigvalsh((gram+gram.T)/2)
    # PSD Gram spectra may have roundoff-size negative eigenvalues.
    if weights[0] < -1e-12 * weights[-1]:
        raise ArithmeticError("indefinite projection covariance")
    return weights[weights > 0] * sided/(rate*count*(window @ window))


class WeightedChiSquare:
    """Distribution of sum(weight_i * Z_i**2), normalized to mean one."""
    def __init__(self, eigenvalues, tolerance=1e-9):
        self.weights = eigenvalues/np.sum(eigenvalues)
        self.tolerance = tolerance
        cutoff = 1.
        while True:
            factors = 2*cutoff*self.weights
            active = factors[factors > 1.]
            if active.size:
                # For t >= cutoff the absolute characteristic function decays at
                # least as the product over these active terms of (2*w*t)^(-1/2).
                tail = 2*math.exp(-.5*np.log(active).sum())/(math.pi*active.size)
                if tail <= tolerance/2:
                    break
            cutoff *= 2
        self.cutoff, self.tail_bound = cutoff, tail
        self.max_quad_error = 0.

    def cdf(self, q):
        if q <= 0:
            return 0.
        def integrand(t):
            if t == 0:
                return (1-q)/math.pi
            u = 2*t*self.weights
            amplitude = math.exp(-.25*np.log1p(u*u).sum())
            phase = .5*np.arctan(u).sum() - q*t
            return amplitude*math.sin(phase)/(math.pi*t)
        integral, error = integrate.quad(integrand, 0, self.cutoff,
            epsabs=self.tolerance/2, epsrel=0, limit=2000)
        self.max_quad_error = max(self.max_quad_error,error)
        if error > self.tolerance/2:
            raise ArithmeticError(f"quadrature did not reach requested accuracy: {error}")
        return .5-integral

    def quantile(self,p):
        high = 2.
        while self.cdf(high) < p:
            high *= 2
        return optimize.brentq(lambda q:self.cdf(q)-p,0,high,xtol=2e-11)


def compare_tail_laws(values, eigen, target, tolerance=1e-9):
    """Compare matched-variance cutoffs against the actual weighted law."""
    mean = float(eigen.sum())
    law = WeightedChiSquare(eigen, tolerance)
    weights = law.weights
    dof = 1/np.sum(weights**2)
    matched = stats.chi2.ppf([.025,.975],dof)/dof
    calibrated = [law.quantile(.025), law.quantile(.975)]
    result = []
    for model, (q_low,q_high) in (("moment_chi2",matched),("weighted_chi2",calibrated)):
        # Interval bounds are estimate/q_high and estimate/q_low.
        # The scale-free pivot distribution is P_hat / window_mean.
        target_to_mean = target/mean
        low_mass = law.cdf(q_low*target_to_mean)
        high_mass = 1-law.cdf(q_high*target_to_mean)
        result.append(dict(model=model, target_value=target, rank=len(weights),
            mean=mean, dof=dof, true_skew=math.sqrt(8)*sum(weights**3)/(sum(weights**2)**1.5),
            matched_skew=math.sqrt(8/dof), q025=q_low, q975=q_high,
            analytic_upper_below=low_mass, analytic_lower_above=high_mass,
            empirical_upper_below=int(np.count_nonzero(values < q_low*target)),
            empirical_lower_above=int(np.count_nonzero(values > q_high*target)),
            trials=len(values), truncation_abs_bound=law.tail_bound,
            quadrature_max_estimate=law.max_quad_error, root_xtol=2e-11))
    return result
