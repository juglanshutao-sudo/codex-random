"""Linear polarimetry with four independent intensity readings in common units."""
from dataclasses import dataclass
from math import erfc, exp, pi, sqrt

import numpy as np


ELLIPSE_95 = -2 * np.log(0.05)


def four_numbers(values, label):
    numbers = np.asarray(values, dtype=float)
    if numbers.shape != (4,) or not np.all(np.isfinite(numbers)):
        raise ValueError(f"{label} requires exactly four finite numbers")
    return numbers


def canonical_axis(degrees):
    """Enforce the half-open interval even if rounding of a tiny negative gives 180."""
    angle = np.remainder(degrees, 180.0)
    return np.where(angle == 180.0, 0.0, angle)


def axial_error(measured, truth):
    """Shortest signed separation of two axes, in [-90, 90) degrees."""
    return (measured - truth + 90.0) % 180.0 - 90.0


def true_state(s0, degree, direction):
    if not np.all(np.isfinite([s0, degree, direction])) or s0 <= 0 or not 0 <= degree <= 1:
        raise ValueError("truth requires finite S0 > 0, degree in [0,1] and a finite direction")
    phase = np.deg2rad(2 * (direction % 180.0))
    return np.array([s0, s0 * degree * np.cos(phase), s0 * degree * np.sin(phase)])


@dataclass
class Design:
    angles: np.ndarray
    matrix: np.ndarray
    singular: np.ndarray
    rank: int
    inverse: np.ndarray | None
    covariance: np.ndarray | None
    sigma: float
    residual_basis: np.ndarray

    @classmethod
    def make(cls, angles, sigma):
        angles = four_numbers(angles, "angles")
        if not np.isfinite(sigma) or sigma < 0:
            raise ValueError("sigma must be finite and nonnegative")
        phase = np.deg2rad(2 * (angles % 180.0))
        matrix = np.column_stack([np.ones(4), np.cos(phase), np.sin(phase)]) / 2
        u, singular, vt = np.linalg.svd(matrix, full_matrices=True)
        threshold = 4 * np.finfo(float).eps * singular[0]
        rank = int(np.count_nonzero(singular > threshold))
        inverse = covariance = None
        if rank == 3:
            inverse = (vt.T / singular) @ u[:, :3].T
            noise_map = sigma * inverse
            covariance = noise_map @ noise_map.T
        return cls(angles, matrix, singular, rank, inverse, covariance, sigma, u[:, rank:])

    def describe(self):
        cond = float(self.singular[0] / self.singular[-1]) if self.rank == 3 else None
        status = "rank_deficient" if cond is None else ("ill_conditioned" if cond >= 50 else "full_rank")
        return dict(angles_deg=self.angles.tolist(), rank=self.rank, singular_values=self.singular.tolist(),
                    condition_number=cond, design_status=status,
                    covariance_stokes=None if self.covariance is None else self.covariance.tolist())

    def polar(self, states):
        """Keep unconstrained linear fits; suppress directions lost in the noise disk."""
        s0, s1, s2 = np.asarray(states).T
        amplitude = np.hypot(s1, s2)
        # The circular bound encloses the 95% confidence ellipse for jointly Gaussian Q,U.
        # It can be conservative when the design stretches one principal axis.
        disk = np.sqrt(ELLIPSE_95 * np.linalg.eigvalsh(self.covariance[1:, 1:])[-1])
        # In exact-intensity mode roundoff can mimic a tiny nonzero polarization.
        roundoff = 32 * np.finfo(float).eps * np.hypot(s0, amplitude) * self.singular[0]/self.singular[-1]
        reliable = amplitude > np.maximum(disk, roundoff)
        direction = canonical_axis(np.rad2deg(np.arctan2(s2, s1)) / 2)
        degree = np.divide(amplitude, s0, out=np.full_like(amplitude, np.nan), where=s0 > 0)
        return degree, direction, reliable

    def check_model(self, values):
        # Project onto the orthogonal residual space. This works even when
        # individual Stokes components cannot be recovered from the design.
        coordinates = self.residual_basis.T @ values
        residuals = self.residual_basis @ coordinates
        df = 4 - self.rank
        sse = float(coordinates @ coordinates)
        check = dict(residual_df=df, sse=sse, chi_square=None, p_value=None)
        if self.sigma == 0:
            tolerance = 64 * np.finfo(float).eps * np.linalg.norm(values)
            check["status"] = ("exact_consistent" if np.linalg.norm(coordinates) <= tolerance
                               else "exact_inconsistent")
        else:
            scaled = coordinates / self.sigma
            chi2 = float(scaled @ scaled)
            # Upper-tail probabilities, for the only possible residual degrees of freedom.
            t = chi2 / 2
            if df == 1:
                probability = erfc(sqrt(t))
            elif df == 2:
                probability = exp(-t)
            else:
                probability = erfc(sqrt(t)) + 2 * sqrt(t/pi) * exp(-t)
            check.update(chi_square=chi2, p_value=probability,
                         status="lack_of_fit" if probability < 0.05 else "compatible")
        return residuals, check

    def whiten_qu(self, qu):
        # SVD of the noise map avoids squaring its condition number. Along
        # these principal axes the Gaussian estimation errors are independent.
        axes, scales, _ = np.linalg.svd(self.inverse[1:], full_matrices=False)
        scales *= self.sigma
        return (qu @ axes) / scales, axes, scales

    def ellipse(self, stokes, direction, passes_disk):
        qu = stokes[1:]
        interval = dict(start_deg=None, end_deg=None, width_deg=180.0, wraps_zero=None)
        result = dict(confidence=0.95, mahalanobis_sq=None, zero_test=None, axis_interval=interval)
        if self.sigma == 0:
            result["confidence"] = None
            # In the deterministic model nonzero linear polarization has a point direction.
            result["zero_test"] = "exact_nonzero" if passes_disk else "exact_zero_within_roundoff"
            if passes_disk:
                interval.update(start_deg=direction, end_deg=direction, width_deg=0.0, wraps_zero=False)
            return result

        center, axes, scales = self.whiten_qu(qu)
        distance = np.hypot(*center)
        radius = np.sqrt(ELLIPSE_95)
        result["mahalanobis_sq"] = float(distance**2)
        if distance <= radius:
            result["zero_test"] = "zero_in_ellipse"
            return result

        # Tangents from the origin to that circle, then transformed back to Q,U.
        # Only their directions matter, so a common positive factor is omitted.
        unit = center / distance
        offset = radius * np.array([-unit[1], unit[0]])
        along = unit * distance * np.sqrt((1-radius/distance)*(1+radius/distance))
        points = axes @ (scales[:, None] * np.column_stack([along-offset, along+offset]))
        edge = np.rad2deg(np.arctan2(points[1], points[0])) / 2
        deltas = axial_error(edge, direction)
        lo, hi = np.min(deltas), np.max(deltas)
        start, end = canonical_axis(np.array([direction + lo, direction + hi]))
        interval.update(start_deg=float(start), end_deg=float(end), width_deg=float(hi-lo),
                        wraps_zero=bool(start > end))
        result["zero_test"] = "zero_excluded"
        return result

    def fit(self, readings):
        values = four_numbers(readings, "intensities")
        result = dict(**self.describe(), sigma=self.sigma, intensities=values.tolist(), stokes=None,
                      degree_linear=None, axis_deg=None, axis_status="rank_deficient")
        residuals, model_fit = self.check_model(values)
        result.update(model_fit=model_fit, residuals=residuals.tolist(), polarization_ellipse=None)
        if self.inverse is None:
            return result
        stokes = self.inverse @ values
        degree, axis, reliable = self.polar(stokes)
        ellipse = self.ellipse(stokes, float(axis), reliable)
        if model_fit["status"] == "exact_inconsistent":
            # No physical state satisfies these exact data. A zero-width error
            # bar about the least-squares projection would imply false certainty.
            ellipse.update(zero_test="exact_model_inconsistent", axis_interval=None)
        result.update(stokes=stokes.tolist(), degree_linear=float(degree) if np.isfinite(degree) else None,
                      axis_deg=float(axis) if reliable else None,
                      axis_status="resolved" if reliable else "low_signal",
                      polarization_ellipse=ellipse)
        return result


def mean_se(samples):
    return dict(mean=float(np.mean(samples)), mc_se=float(np.std(samples, ddof=1)/np.sqrt(len(samples))))


def trial_metrics(design, values, truth, true_axis):
    if design.inverse is None:
        return None, None
    states = values @ design.inverse.T
    error = states - truth
    degree, axis, reliable = design.polar(states)
    # Average of squared Q,U errors per replicate, preserving their covariance.
    loss = np.mean(np.square(error[:, 1:]), axis=1)
    result = dict(mean_stokes_error=error.mean(axis=0).tolist(),
                  sample_covariance=np.cov(error.T).tolist(),
                  linear_mse=mean_se(loss), predicted_linear_mse=float(np.trace(design.covariance[1:, 1:])/2),
                  axis_resolved_count=int(np.sum(reliable)),
                  positive_s0_count=int(np.isfinite(degree).sum()),
                  mean_degree_positive_s0=float(np.nanmean(degree)) if np.isfinite(degree).any() else None,
                  axis_mae_resolved_deg=None)
    if design.sigma > 0:
        whitened, _, _ = design.whiten_qu(states[:, 1:])
        excluded = np.hypot(whitened[:, 0], whitened[:, 1]) > np.sqrt(ELLIPSE_95)
    else:
        excluded = reliable
    result["ellipse_nonzero_count"] = int(np.sum(excluded))
    result["ellipse_nonzero_fraction"] = float(np.mean(excluded))
    result["axis_resolved_fraction"] = float(np.mean(reliable))
    # The axis of the input is undefined exactly at zero polarization.
    if np.hypot(*truth[1:]) > 0 and reliable.any():
        result["axis_mae_resolved_deg"] = float(np.abs(axial_error(axis[reliable], true_axis)).mean())
    return result, loss
