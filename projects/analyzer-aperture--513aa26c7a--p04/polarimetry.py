"""Linear polarimetry with four independent intensity readings in common units."""
from dataclasses import dataclass

import numpy as np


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

    @classmethod
    def make(cls, angles, sigma):
        angles = four_numbers(angles, "angles")
        if not np.isfinite(sigma) or sigma < 0:
            raise ValueError("sigma must be finite and nonnegative")
        phase = np.deg2rad(2 * (angles % 180.0))
        matrix = np.column_stack([np.ones(4), np.cos(phase), np.sin(phase)]) / 2
        u, singular, vt = np.linalg.svd(matrix, full_matrices=False)
        threshold = 4 * np.finfo(float).eps * singular[0]
        rank = int(np.count_nonzero(singular > threshold))
        inverse = covariance = None
        if rank == 3:
            inverse = (vt.T / singular) @ u.T
            noise_map = sigma * inverse
            covariance = noise_map @ noise_map.T
        return cls(angles, matrix, singular, rank, inverse, covariance, sigma)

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
        disk = np.sqrt(5.99146454710798 * np.linalg.eigvalsh(self.covariance[1:, 1:])[-1])
        # In exact-intensity mode roundoff can mimic a tiny nonzero polarization.
        roundoff = 32 * np.finfo(float).eps * np.hypot(s0, amplitude) * self.singular[0]/self.singular[-1]
        reliable = amplitude > np.maximum(disk, roundoff)
        direction = canonical_axis(np.rad2deg(np.arctan2(s2, s1)) / 2)
        degree = np.divide(amplitude, s0, out=np.full_like(amplitude, np.nan), where=s0 > 0)
        return degree, direction, reliable

    def fit(self, readings):
        values = four_numbers(readings, "intensities")
        result = dict(**self.describe(), sigma=self.sigma, intensities=values.tolist(), stokes=None,
                      degree_linear=None, axis_deg=None, axis_status="rank_deficient")
        if self.inverse is None:
            return result
        stokes = self.inverse @ values
        degree, axis, reliable = self.polar(stokes)
        result.update(stokes=stokes.tolist(), degree_linear=float(degree) if np.isfinite(degree) else None,
                      axis_deg=float(axis) if reliable else None,
                      axis_status="resolved" if reliable else "low_signal",
                      residuals=(values-self.matrix @ stokes).tolist())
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
    # The axis of the input is undefined exactly at zero polarization.
    if np.hypot(*truth[1:]) > 0 and reliable.any():
        result["axis_mae_resolved_deg"] = float(np.abs(axial_error(axis[reliable], true_axis)).mean())
    return result, loss
