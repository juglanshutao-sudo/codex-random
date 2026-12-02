"""Conditional follow-up scheduling for two fixed competing sinusoidal frequencies."""
from dataclasses import dataclass
import numpy as np


def finite_vector(values, name):
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or array.size == 0 or not np.isfinite(array).all():
        raise ValueError(f"{name} must be a nonempty vector of finite numbers")
    return array


def design(times, origin, frequency):
    # Reduce complete cycles before trigonometric evaluation.
    phase = 2*np.pi*np.remainder((times - origin)*frequency, 1.0)
    return np.column_stack((np.ones(times.size), np.cos(phase), np.sin(phase)))


@dataclass
class Harmonic:
    frequency: float
    origin: float
    offset: float
    beta: np.ndarray
    uncertainty_factor: np.ndarray
    chi2: float
    condition_number: float

    def predict(self, times):
        matrix = design(times, self.origin, self.frequency)
        prediction = self.offset + matrix @ self.beta
        variance = np.sum((matrix @ self.uncertainty_factor)**2, axis=1)
        return prediction, variance


def fit_pair(times, values, sigma, frequencies):
    t = finite_vector(times, "history time")
    y = finite_vector(values, "history value")
    s = finite_vector(sigma, "history sigma")
    f = finite_vector(frequencies, "frequencies")
    if t.size != y.size or t.size != s.size or t.size < 4:
        raise ValueError("history needs at least four rows with matching value and sigma")
    if np.any(s <= 0):
        raise ValueError("history sigma must be positive")
    if len(f) != 2 or np.any(f <= 0) or f[0] == f[1]:
        raise ValueError("provide two distinct positive frequencies")
    origin, offset = float(t.min()), float(np.median(y))
    fits = []
    for frequency in f:
        matrix = design(t, origin, frequency)/s[:, None]
        u, singular, vt = np.linalg.svd(matrix, full_matrices=False)
        if singular[-1] <= 1e-10*singular[0]:
            raise ValueError(f"rank-deficient or poorly conditioned fit at {frequency:g}")
        factor = vt.T/singular
        response = (y - offset)/s
        beta = factor @ (u.T @ response)
        residual = response - matrix @ beta
        fits.append(Harmonic(float(frequency), origin, offset, beta, factor,
                             float(residual @ residual), float(singular[0]/singular[-1])))
    return fits


def winner(fits):
    a, b = (m.chi2 for m in fits)
    if abs(a-b) <= 1e-10*max(1.0, a, b):
        return None
    return 0 if a < b else 1


def forecast(fits, times, sigma):
    t = finite_vector(times, "slot time")
    s = finite_vector(sigma, "slot sigma")
    if s.size != t.size or np.any(s <= 0):
        raise ValueError("each slot needs a positive sigma")
    if np.unique(t).size != t.size:
        raise ValueError("slot times must be unique")
    (mu1, v1), (mu2, v2) = (model.predict(t) for model in fits)
    score = (mu1 - mu2)**2/(s*s + v1 + v2)
    if not np.isfinite(score).all():
        raise ValueError("slot prediction overflow; check time, frequency or error units")
    return mu1, v1, mu2, v2, score


SCORE_ATOL = 1e-12
SCORE_RTOL = 1e-12


def rank_slots(times, scores):
    """Group by distance to each group's largest score; ties list the earliest first."""
    times = np.asarray(times)
    scores = np.asarray(scores)
    by_score = np.argsort(-scores, kind="stable")
    ranked = []
    start = 0
    groups = 0
    while start < len(by_score):
        peak = scores[by_score[start]]
        tolerance = SCORE_ATOL + SCORE_RTOL*peak
        stop = start + 1
        while stop < len(by_score) and peak - scores[by_score[stop]] <= tolerance:
            stop += 1
        members = by_score[start:stop]
        ranked.extend(members[np.argsort(times[members])].tolist())
        groups += 1
        start = stop
    if scores[by_score[0]] <= SCORE_ATOL:
        status = "no_discrimination"
    elif len(ranked) == 1:
        status = "single_slot"
    elif groups == 1:
        status = "equivalent_slots"
    else:
        status = "ranked"
    return ranked, status


def best_slot(times, scores):
    return rank_slots(times, scores)[0][0]
