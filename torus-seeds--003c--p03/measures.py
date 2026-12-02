"""Independent geometric and Fourier diagnostics for unit torus point sets."""
import numpy as np
from scipy.spatial import cKDTree

FREQUENCIES = np.arange(-12, 13)
KX, KY = np.meshgrid(FREQUENCIES, FREQUENCIES, indexing="ij")
RADIAL = np.hypot(KX, KY)
RING = (RADIAL >= 8) & (RADIAL <= 12)
SECTOR = np.floor(((np.arctan2(KY, KX) + np.pi/16) % np.pi) / (np.pi/8)).astype(int)
MESH = np.stack(np.meshgrid(np.arange(64)/64, np.arange(64)/64), axis=-1).reshape(-1, 2)


def power(points):
    """Direct point periodogram, with no rasterization or pixel window."""
    arr = np.asarray(points)
    px = np.exp(-2j * np.pi * np.outer(FREQUENCIES, arr[:, 0]))
    py = np.exp(-2j * np.pi * np.outer(FREQUENCIES, arr[:, 1]))
    amplitudes = np.einsum("ix,jx->ij", px, py)
    return np.abs(amplitudes)**2 / len(arr)


def audit(points):
    arr = np.asarray(points)
    i, j = np.triu_indices(len(arr), k=1)
    direct = np.abs(arr[i] - arr[j])
    crosses = np.any(direct > 0.5, axis=1)
    nearest = np.linalg.norm(np.minimum(direct, 1 - direct), axis=1)
    holes, _ = cKDTree(arr, boxsize=1).query(MESH)
    spectrum = power(arr)
    sectors = [spectrum[RING & (SECTOR == sector)].mean() for sector in range(8)]
    return {
        "min_pair": float(nearest.min()) if nearest.size else None,
        "min_seam_pair": float(nearest[crosses].min()) if crosses.any() else None,
        "hole": float(holes.max()),
        "low_power": float(spectrum[(RADIAL > 0) & (RADIAL <= 4)].mean()),
        "sector_cv": float(np.std(sectors) / np.mean(sectors)),
    }
