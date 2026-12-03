"""Four exposures, one shared step. All public angles use the units in their names."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Settings:
    step: float = 102.
    harmonic: float = 0.
    span: float = 4.8
    noise: float = .01
    seed: int = 17
    center: float = -135.

    def __post_init__(self):
        for name, low, high in [('step', 60, 120), ('harmonic', 0, 1),
                                ('span', 0, 4*np.pi), ('noise', 0, 1),
                                ('center', -360, 360)]:
            if not low <= getattr(self, name) <= high:
                raise ValueError(f'{name} must be within [{low:g}, {high:g}]')
        if self.seed < 0:
            raise ValueError('seed must be nonnegative')


def clean_frames(settings):
    y, x = np.mgrid[-1:1:16j, -1:1:24j]
    field = 0.68*x + 0.23*np.sin(1.7*y) + .09*np.cos(3*x + y)
    unit_field = (field - field.min())/np.ptp(field) - .5
    phase = np.deg2rad(settings.center) + settings.span*unit_field
    background = .50 + .045*y
    amplitude = .28 + .05*np.cos(x + y)
    amplitude[((x + .36)/.33)**2 + ((y - .12)/.48)**2 < 1] *= .09
    t = phase + np.arange(4)[:, None, None]*np.deg2rad(settings.step)
    clean = background + amplitude*(np.cos(t) + settings.harmonic*np.cos(2*t+.6))
    return clean, phase, amplitude


def observe(settings):
    clean, truth, amplitude = clean_frames(settings)
    white = np.random.default_rng(settings.seed).standard_normal(clean.shape)
    return clean + settings.noise*white, truth, amplitude


def reconstruct(frames, degree):
    t = np.arange(4)*np.deg2rad(degree)
    x = np.column_stack([np.ones(4), np.cos(t), np.sin(t)])
    coeff = np.linalg.lstsq(x, frames.reshape(4, -1), rcond=None)[0]
    return np.arctan2(-coeff[2], coeff[1]).reshape(frames.shape[1:])


def profile(frames):
    # [-1, k, -k, 1] annihilates the three design columns, k = 1+2cos(delta).
    # The orthogonal residual is one-dimensional for four frames.
    u, v = (frames[3]-frames[0]).ravel(), (frames[1]-frames[2]).ravel()
    a, b, c = u@u/u.size, u@v/u.size, v@v/u.size

    def mse(degree):
        k = 1 + 2*np.cos(np.deg2rad(degree))
        # Direct evaluation avoids cancellation near exact fits.
        return np.mean((u+k*v)**2)/(2*(1+k*k))

    # Rayleigh quotient on [1,k]. Its only interior minimum can come
    # from the least eigenvector. Include both constrained endpoints.
    _, vecs = np.linalg.eigh([[a, b], [b, c]])
    q, w = vecs[:, 0]
    candidates = [60., 120.]
    if abs(q) > 1e-14 and 0 <= w/q <= 2:
        candidates.append(np.rad2deg(np.arccos((w/q-1)/2)))
    best = float(min(candidates, key=mse))
    probe = np.array([mse(d) for d in [60., 90., 120.]])
    centered = frames - frames.mean(axis=0)
    scale_sq = float(np.mean(centered**2))
    tolerance = 1e-24*scale_sq + 1e-13*max(probe)
    flat = np.ptp(probe) <= tolerance
    grid = np.linspace(60, 120, 121)
    curve = np.array([mse(d) for d in grid])
    h = .05
    # Symmetric finite difference in intensity² / degree², or one-sided at boundary.
    center = np.clip(best, 60+h, 120-h)
    curvature = (mse(center-h)-2*mse(center)+mse(center+h))/h**2
    return (None if flat else best), grid, curve, float(mse(best)), float(curvature)


def circular_error(phase, truth):
    return np.arctan2(np.sin(phase-truth), np.cos(phase-truth))


def analyze(frames, truth, step, intensity_unit=1.):
    if frames.ndim != 3 or frames.shape[0] != 4 or frames.shape[1:] != truth.shape:
        raise ValueError('expected frames shaped (4,H,W) and matching truth (H,W)')
    if not np.isfinite(frames).all() or not np.isfinite(truth).all():
        raise ValueError('frames and truth must be finite')
    if not np.isfinite(intensity_unit) or intensity_unit <= 0:
        raise ValueError('intensity_unit must be finite and positive')
    estimate, grid, curve, loss, curvature = profile(frames)
    scale = float(np.sqrt(np.mean((frames-frames.mean(axis=0))**2)))
    if scale > 0:
        # Include the continuous best even when no half-degree sample passes the test.
        close = grid[curve <= loss + (.01*scale)**2]
        if estimate is not None:
            close = np.append(close, estimate)
        width = float(np.ptp(close)) if close.size else None
    else:
        width = None
    sine, cosine = frames[3]-frames[1], frames[0]-frames[2]
    mask = np.hypot(sine, cosine)/2 >= .09*intensity_unit
    phase = {'fixed': np.arctan2(sine, cosine), 'known': reconstruct(frames, step)}
    if estimate is not None:
        phase['shared'] = reconstruct(frames, estimate)
    metrics = {
        'step_hat_deg': estimate, 'step_error_deg': None if estimate is None else estimate-step,
        'status': 'flat' if estimate is None else ('boundary' if estimate in [60., 120.] else 'interior'),
        'profile_residual_rms': np.sqrt(loss), 'curvature_per_deg2': curvature,
        'temporal_rms': scale, 'residual_fraction': np.sqrt(loss)/scale if scale else None,
        'near_optimal_width_deg': width,
        'valid_pixels': int(mask.sum()), 'total_pixels': mask.size, 'coverage': float(mask.mean()),
    }
    errors = {}
    for method in ('fixed', 'shared', 'known'):
        err = circular_error(phase[method], truth) if method in phase else np.full_like(truth, np.nan)
        errors[method] = np.where(mask, err, np.nan)
        valid = err[mask] if method in phase else np.empty(0)
        resultant = np.mean(np.exp(1j*valid)) if valid.size else 0j
        metrics[method+'_circular_bias_rad'] = float(np.angle(resultant)) if abs(resultant)>1e-12 else None
        metrics[method+'_rmse_rad'] = float(np.sqrt(np.mean(valid**2))) if valid.size else None
        metrics[method+'_p95_rad'] = float(np.quantile(np.abs(valid), .95)) if valid.size else None
    metrics['paired_gain_rad'] = (metrics['fixed_rmse_rad']-metrics['shared_rmse_rad']
                                  if metrics['shared_rmse_rad'] is not None else None)
    return metrics, errors, mask, grid, curve
