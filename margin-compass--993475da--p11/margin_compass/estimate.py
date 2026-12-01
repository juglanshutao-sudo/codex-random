"""Projection-profile features and a small, portable trained angle regressor."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage, signal

MODEL = Path(__file__).resolve().parent.parent / "model" / "angle.json"
GRID = np.arange(-7.0, 7.01, 0.5)
NAMES = ["peak_deg", "near_peak_centroid_deg", "parabolic_peak_deg"]
FEATURE_VERSION = "row-linear-bins-v1"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_page(path):
    with Image.open(path) as original:
        if getattr(original, "n_frames", 1) != 1:
            raise ValueError("Supply one page per image. Split multi-page inputs first.")
        page = ImageOps.exif_transpose(original)
        rgba = page.convert("RGBA")
        return Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba).convert("RGB")


def foreground(image):
    thumb = image.convert("L")
    thumb.thumbnail((660, 660), Image.Resampling.LANCZOS)
    a = np.asarray(thumb, dtype=np.float32)
    local = ndimage.gaussian_filter(a, 4.0)
    # Local paper estimate withstands an illumination gradient across the scanner bed.
    mask = local - a > max(12.0, float(np.percentile(local - a, 98)) * 0.17)
    labels, count = ndimage.label(mask, structure=np.ones((3, 3)))
    components = ndimage.find_objects(labels)
    sizes = np.bincount(labels.ravel(), minlength=count + 1)
    wanted = np.zeros(count + 1, dtype=bool)
    for label, bounds in enumerate(components, 1):
        if bounds is None:
            continue
        rows, cols = bounds
        h, w = rows.stop - rows.start, cols.stop - cols.start
        # Drop scan edges, ruled lines, tiny specks and solid illustrations.
        if (2 <= h <= a.shape[0] * 0.25 and 1 <= w <= a.shape[1] * 0.30
                and w / h < 14 and h / w < 10 and 3 <= sizes[label] <= a.size * 0.012):
            wanted[label] = True
    y, x = np.nonzero(wanted[labels])
    stats = {"components": int(wanted.sum()), "ink_fraction": round(len(x) / a.size, 5),
             "thumbnail_size": list(thumb.size)}
    if len(x) > 28000:
        index = np.linspace(0, len(x) - 1, 28000).astype(int)
        y, x = y[index], x[index]
    return y, x, stats


def scores(y, x):
    # A positive source angle makes rows rise to the right. Undo it by projecting
    # y + x*tan(angle) onto the vertical axis. Linear bins reduce rounding jitter.
    x = x - np.mean(x)
    y = y - np.min(y) + abs(x).max() * np.tan(np.deg2rad(8)) + 3
    n = int(y.max() + abs(x).max() * 0.15 + 5)
    strength, profiles = [], []
    for angle in GRID:
        v = y + x * np.tan(np.deg2rad(angle))
        lower = v.astype(int)
        fraction = v - lower
        profile = (np.bincount(lower, 1 - fraction, minlength=n)
                   + np.bincount(lower + 1, fraction, minlength=n))
        profiles.append(profile)
        strength.append(np.square(np.diff(profile)).sum())
    return np.asarray(strength), profiles


def features(image):
    y, x, stats = foreground(image)
    reasons = []
    if stats["components"] < 16 or len(x) < 100:
        return None, stats, ["insufficient_text"]
    curve, profiles = scores(y, x)
    i = int(np.argmax(curve))
    peak = GRID[i]
    region = np.abs(GRID - peak) <= 1.0
    weights = np.maximum(curve[region] - np.min(curve[region]), 1e-12)
    centroid = np.average(GRID[region], weights=weights)
    vertex = peak
    if 0 < i < len(GRID) - 1:
        left, center, right = curve[i - 1:i + 2]
        denom = left - 2 * center + right
        if denom < 0:
            vertex += 0.25 * (left - right) / denom
    contrast = curve[i] / max(float(np.median(curve)), 1e-9)
    smooth = ndimage.gaussian_filter1d(profiles[i], 1.2)
    peaks, _ = signal.find_peaks(smooth, prominence=0.14 * smooth.max(), distance=4)
    stats.update(peak_deg=float(peak), peak_ratio=round(float(contrast), 3), line_peaks=len(peaks))
    if abs(peak) >= 6.5:
        reasons.append("range_limit")
    if contrast < 1.55 or len(peaks) < 3:
        reasons.append("weak_line_structure")
    # Independently score the top and bottom ink halves to expose mixed orientations.
    top = y <= np.median(y)
    if top.sum() >= 80 and (~top).sum() >= 80:
        band_peaks = [float(GRID[np.argmax(scores(y[s], x[s])[0])]) for s in (top, ~top)]
        stats["band_peaks_deg"] = band_peaks
        if abs(band_peaks[1] - band_peaks[0]) > 1.5:
            reasons.append("bands_disagree")
    return [float(peak), float(centroid), float(vertex)], stats, reasons


def load_model(path=MODEL):
    model = json.loads(Path(path).read_text())
    if model["feature_version"] != FEATURE_VERSION or model["feature_names"] != NAMES:
        raise ValueError("Incompatible model feature definition")
    w = np.asarray(model["coefficients"], dtype=float)
    if w.shape != (len(NAMES),) or not np.isfinite(w).all() or not np.isfinite(model["intercept"]):
        raise ValueError("Invalid model coefficients")
    return model


def estimate(image, model):
    vector, stats, reasons = features(image)
    angle = None
    if vector is not None:
        angle = round(float(np.dot(vector, model["coefficients"]) + model["intercept"]), 4)
        if abs(angle) > 6 and "range_limit" not in reasons:
            reasons.append("range_limit")
    return {"status": "review" if reasons else "suggested", "reasons": reasons,
            "source_skew_ccw_deg": angle, "diagnostics": stats}
