"""Poisson thinning and Richardson–Lucy on a periodic image domain."""

import numpy as np
from scipy.fft import irfft2, rfft2
from scipy.special import xlogy

STEPS = (1, 2, 3, 4, 6, 8, 10, 12, 16, 24, 32, 48, 64)
TRAIN = 0.8


class Operator:
    """An odd-sized, centered PSF embedded in a periodic image grid."""

    def __init__(self, shape, psf):
        psf = np.asarray(psf, dtype=float)
        if (psf.ndim != 2 or any(n % 2 == 0 for n in psf.shape)
                or any(k > n for k, n in zip(psf.shape, shape))):
            raise ValueError("PSF must have odd dimensions fitting the image")
        if not np.isfinite(psf).all() or np.any(psf < 0) or not np.any(psf > 0):
            raise ValueError("PSF weights must be finite, nonnegative, with positive sum")
        # Scaling first preserves the normalized PSF even near the float maximum.
        psf = psf / psf.max()
        kernel = np.zeros(shape, dtype=float)
        h, w = psf.shape
        kernel[:h, :w] = psf / psf.sum()
        self.shape = tuple(shape)
        self.transfer = rfft2(np.roll(kernel, (-(h//2), -(w//2)), axis=(0, 1)))

    @classmethod
    def gaussian(cls, shape, sigma):
        if not np.isfinite(sigma) or sigma <= 0:
            raise ValueError("Gaussian sigma must be positive and finite")
        # Shortest periodic distance gives the unit-mass kernel on the actual grid.
        axes = [np.minimum(np.arange(n), n - np.arange(n)) for n in shape]
        r2 = axes[0][:, None]**2 + axes[1][None, :]**2
        kernel = np.exp(-0.5 * (np.sqrt(r2) / sigma)**2)
        op = cls.__new__(cls)
        op.shape = tuple(shape)
        op.transfer = rfft2(kernel / kernel.sum())
        return op

    def forward(self, image):
        return irfft2(rfft2(image) * self.transfer, s=self.shape)

    def adjoint(self, image):
        return irfft2(rfft2(image) * self.transfer.conj(), s=self.shape)


def split_counts(counts, rng):
    counts = np.asarray(counts)
    if (not np.issubdtype(counts.dtype, np.number) or np.iscomplexobj(counts)
            or not np.isfinite(counts).all() or np.any(counts < 0)
            or np.any(counts >= 2**63) or np.any(np.floor(counts) != counts)):
        raise ValueError("Counts must contain nonnegative finite integers below 2^63")
    counts = counts.astype(np.int64, copy=False)
    fit = rng.binomial(counts, TRAIN)
    return fit, counts - fit


def richardson_lucy(counts, op, steps=STEPS):
    """Yield (iteration, object counts, sensor counts); leading axes index images."""
    counts = np.asarray(counts, dtype=float)
    estimate = np.broadcast_to(counts.mean(axis=(-2, -1), keepdims=True), counts.shape).copy()
    prediction = estimate.copy()
    for k in range(1, max(steps) + 1):
        correction = op.adjoint(counts / np.maximum(prediction, 1e-15))
        estimate = estimate * np.maximum(correction, 0)
        prediction = np.maximum(op.forward(estimate), 0)
        if k in steps:
            yield k, estimate, prediction


def poisson_loss(observed, prediction):
    """Mean Poisson NLL, omitting log(y!). A positive observation at zero has +inf loss."""
    return (prediction - xlogy(observed, prediction)).mean(axis=(-2, -1))


def validation_curve(fit, valid, op, crop=(slice(None), slice(None))):
    losses = []
    for _, _, prediction in richardson_lucy(fit, op):
        ix = (Ellipsis, *crop)
        losses.append(poisson_loss(valid[ix], prediction[ix] * ((1 - TRAIN) / TRAIN)))
    return np.stack(losses, axis=-1)


def relative_error(estimate, truth):
    return np.sum((estimate - truth)**2, axis=(-2, -1)) / np.sum(truth**2, axis=(-2, -1))
