"""One-axis free diffusion with a rectangular exposure and independent readout errors."""
from dataclasses import dataclass
import math
import random


@dataclass(frozen=True)
class Camera:
    diffusion: float
    interval: float
    exposure: float
    sigma: float
    frames: int

    def __post_init__(self):
        values = (self.diffusion, self.interval, self.exposure, self.sigma)
        if any(not math.isfinite(x) or x < 0 for x in values):
            raise ValueError("D, interval, exposure and sigma must be finite and nonnegative")
        if not (0 < self.interval and self.exposure <= self.interval):
            raise ValueError("require interval > 0 and 0 <= exposure <= interval")
        if not 3 <= self.frames <= 100_000:
            raise ValueError("require 3..100000 observations per track")
        # Keep the fourth powers needed by Monte Carlo error bars in floating-point range.
        if any(x > 1e12 or 0 < x < 1e-15 for x in values):
            raise ValueError("positive physical inputs must be in [1e-15, 1e12]; rescale units")


def simulate(camera, seed):
    """Return (time, actual position at shutter start, exposure mean, observation)."""
    rng = random.Random(seed)
    open_sd = math.sqrt(2 * camera.diffusion * camera.exposure)
    residual_sd = math.sqrt(camera.diffusion * camera.exposure / 6)
    closed_sd = math.sqrt(2 * camera.diffusion * (camera.interval - camera.exposure))
    position = 0.0
    for frame in range(camera.frames):
        open_step = rng.gauss(0, open_sd)
        average = position + open_step / 2 + rng.gauss(0, residual_sd)
        observed = average + rng.gauss(0, camera.sigma)
        yield frame * camera.interval, position, average, observed
        position += open_step + rng.gauss(0, closed_sd)


def estimates(observations, interval):
    increments = [y - x for x, y in zip(observations, observations[1:])]
    m = len(increments)
    second = math.fsum(x*x for x in increments) / m
    lag = math.fsum(x*y for x, y in zip(increments, increments[1:])) / (m-1)
    single = second / (2*interval)
    return second, lag, single, single + lag / interval


def theory(camera):
    m = camera.frames - 1
    d, dt = camera.diffusion, camera.interval
    b = d * camera.exposure / 3 - camera.sigma**2
    a = 2*d*dt - 2*b
    var_second = (2*m*a*a + 4*(m-1)*b*b) / m**2
    var_lag = ((m-1)*(a*a + b*b) + 2*(m-2)*b*b) / (m-1)**2
    cov = 4*a*b / m
    var_single = var_second / (4*dt**2)
    var_cve = var_single + (var_lag + cov) / dt**2
    mse_single = var_single + (b / dt)**2
    return dict(step2_exact=a, lag1_exact=b, one_bias_exact=-b/dt,
                cve_bias_exact=0.0, one_rmse_exact=math.sqrt(mse_single),
                cve_rmse_exact=math.sqrt(var_cve),
                mse_gap_exact=mse_single-var_cve)


def crossing(frames):
    """Roots of (MSE_one - MSE_cve)/D² in reduced error r, for D > 0."""
    m = frames - 1
    if m == 2:
        return -1.0, None
    c = -4 / (m-1)
    l = -8 / (m*(m-1))
    q = 1 - (7 - 2/(m-1))/(m-1) + 8/m
    root = math.sqrt(l*l - 4*q*c)
    return (-l-root)/(2*q), (-l+root)/(2*q)
