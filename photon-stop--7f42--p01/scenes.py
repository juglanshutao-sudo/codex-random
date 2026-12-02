"""Independent smooth geometries and reproducible Poisson acquisitions."""
import numpy as np

from model import Operator, split_counts

FAMILIES = ("points", "line", "steps")
LIGHT = (0.5, 2., 8.)
FACTORS = (0.8, 1., 1.2)
SHAPE = (48, 48)
SIGMA = 1.5
PARTITIONS = {"development": 21941, "holdout": 87011, "probe": 93117, "demo": 12073}


def scene(family, rng):
    y, x = np.indices(SHAPE, dtype=float)
    x -= rng.uniform(19, 29)
    y -= rng.uniform(19, 29)
    theta = rng.uniform(0, np.pi)
    u = np.cos(theta) * x + np.sin(theta) * y
    v = -np.sin(theta) * x + np.cos(theta) * y
    background = rng.uniform(.02, .09)
    core = flank = np.zeros(SHAPE, dtype=bool)
    if family == "points":
        width = rng.uniform(.55, 1.1)
        gap = rng.uniform(2.5, 7.)
        weight = rng.uniform(.55, 1.)
        signal = np.exp(-((u-gap/2)**2 + v*v)/(2*width**2))
        signal += weight * np.exp(-((u+gap/2)**2 + v*v)/(2*width**2))
    elif family == "line":
        width = rng.uniform(.5, 1.15)
        length = rng.uniform(9., 16.)
        signal = np.exp(-.5 * (v/width)**2) * np.exp(-(u/length)**8)
        core = (np.abs(u) < .7*length) & (np.abs(v) < .75)
        flank = (np.abs(u) < .7*length) & (np.abs(v) >= 3.) & (np.abs(v) < 5.)
    elif family == "steps":
        spacing = rng.uniform(3., 9.)
        width = rng.uniform(.5, 1.4)
        signal = .3*(1+np.tanh((u+spacing)/width)) + .2*(1+np.tanh((u-spacing)/width))
    else:
        raise ValueError(f"unknown scene {family}")
    truth = signal + background
    return truth / truth.mean(), core, flank


def make_trial(part, family, exposure, index, sigma=SIGMA, pad=0, split_seed=0):
    # Stable IEEE representation lets the CLI select an arbitrary positive exposure.
    key = np.float64(exposure).view(np.uint64).item()
    seed = np.random.SeedSequence([PARTITIONS[part], FAMILIES.index(family), key, index])
    geometry_seed, noise_seed, thin_seed = seed.spawn(3)
    truth, core, flank = scene(family, np.random.default_rng(geometry_seed))
    field = np.pad(truth, pad, mode="reflect") if pad else truth
    op = Operator.gaussian(field.shape, sigma)
    blurred = np.maximum(op.forward(field), 0)
    if pad:
        blurred = blurred[pad:-pad, pad:-pad]
    counts = np.random.default_rng(noise_seed).poisson(exposure * blurred)
    if split_seed:
        thin_seed = np.random.SeedSequence([*thin_seed.generate_state(4), split_seed])
    fit, valid = split_counts(counts, np.random.default_rng(thin_seed))
    return truth, counts, fit, valid, core, flank


def contrast(image, core, flank):
    """Michelson contrast from two bands defined by the simulated line geometry."""
    a = (image*core).sum(axis=(-2, -1)) / core.sum(axis=(-2, -1))
    b = (image*flank).sum(axis=(-2, -1)) / flank.sum(axis=(-2, -1))
    return (a - b) / np.maximum(a + b, 1e-15)
