"""Cauchy integral-breadth simulation. All internal angular breadths are radians in 2θ."""
from dataclasses import dataclass
from math import cos, radians, sin, tan
import random
from statistics import fmean


@dataclass(frozen=True)
class Fit:
    reason: str
    intercept_rad: float | None = None
    slope_rad: float | None = None
    size_nm: float | None = None
    strain_ue: float | None = None


def fit(two_theta_deg, widths_rad, k_lambda_nm, single=False):
    if len(two_theta_deg) != len(widths_rad) or not widths_rad:
        raise ValueError("angles and widths must form a nonempty paired series")
    # The single-peak control only uses the first (lowest-angle) observation.
    if single:
        two_theta_deg, widths_rad = two_theta_deg[:1], widths_rad[:1]
    if any(width <= 0 for width in widths_rad):
        return Fit('nonpositive_width')
    theta = [radians(value / 2) for value in two_theta_deg]
    x = [sin(t) for t in theta]
    y = [width * cos(t) for t, width in zip(theta, widths_rad)]
    if single:
        intercept, slope = y[0], 0.0
    else:
        xbar, ybar = fmean(x), fmean(y)
        spread = sum((v - xbar)**2 for v in x)
        if max(x) == min(x) or spread == 0:
            return Fit('degenerate_angles')
        slope = sum((v - xbar) * (w - ybar) for v, w in zip(x, y)) / spread
        intercept = ybar - slope * xbar
    strain = slope * 250000
    size = k_lambda_nm / intercept if intercept != 0 else None
    if intercept <= 0:
        return Fit('nonpositive_intercept', intercept, slope, size, strain)
    reason = 'negative_strain' if strain < -1e-6 else 'ok'
    return Fit(reason, intercept, slope, size, strain)


def angles_for_span(span):
    return [70.0 + span * (i / 5 - 0.5) for i in range(6)]


def disturbances(seed, trial):
    # Each trial is directly replayable, independent of loop order and run length.
    rng = random.Random(f'bragg-v1/{seed}/{trial}')
    return [(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(6)]


def peaks(cfg, angles, strain_ue, bias_mrad, noise):
    k_lambda = cfg['shape_factor'] * cfg['wavelength_nm']
    rows = []
    for angle, (zs, zr) in zip(angles, noise, strict=True):
        theta = radians(angle / 2)
        physical = (k_lambda / cfg['size_nm'] + 4e-6 * strain_ue * sin(theta)) / cos(theta)
        instrument = (0.70 + 0.25 * tan(theta)) * 0.001
        sample = physical + instrument + zs * cfg['sample_noise_mrad'] * 0.001
        standard = instrument + (bias_mrad + zr * cfg['standard_noise_mrad']) * 0.001
        rows.append(dict(two_theta_deg=angle, intrinsic_rad=physical, instrument_rad=instrument,
                         sample_rad=sample, standard_rad=standard, corrected_rad=sample-standard))
    return rows


def compare(rows, cfg):
    angles = [row['two_theta_deg'] for row in rows]
    width = [row['corrected_rad'] for row in rows]
    observed = [row['sample_rad'] for row in rows]
    k_lambda = cfg['wavelength_nm'] * cfg['shape_factor']
    # A nonphysical measurement cannot be rescued by subtracting another one.
    standard = [row['standard_rad'] for row in rows]
    corrected = fit(angles, width, k_lambda)
    single = fit(angles, width, k_lambda, single=True)
    if any(value <= 0 for value in observed + standard):
        corrected = Fit('nonpositive_observation')
    if min(observed[0], standard[0]) <= 0:
        single = Fit('nonpositive_observation')
    uncorrected = (Fit('nonpositive_observation') if any(v <= 0 for v in observed)
                   else fit(angles, observed, k_lambda))
    return {'corrected': corrected, 'uncorrected': uncorrected, 'single': single}
