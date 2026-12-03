"""Compare positive-axis PCoA and Lingoes for a labelled dissimilarity CSV."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))
    if not rows:
        raise ValueError("empty CSV")
    labels = rows[0][1:]
    if len(labels) < 2 or any(not s.strip() for s in labels) or len(set(labels)) != len(labels):
        raise ValueError("supply at least two unique, nonempty column labels")
    if len(rows) != len(labels) + 1 or any(len(row) != len(labels) + 1 for row in rows[1:]):
        raise ValueError("expected a square table with row labels")
    if [r[0] for r in rows[1:]] != labels:
        raise ValueError("row labels must match column labels in order")
    return labels, np.array([r[1:] for r in rows[1:]], dtype=float)


def decompose(d):
    square = d**2
    means = square.mean(axis=0)
    gram = -0.5 * (square - means - means[:, None] + means.mean())
    values, vectors = np.linalg.eigh((gram + gram.T) / 2)
    return values[::-1], vectors[:, ::-1]


def projection(values, vectors, k, tol):
    threshold = tol * np.abs(values).max()
    positive = values > threshold
    used = min(k, int(positive.sum()))
    split = 0 < used < positive.sum() and values[used - 1] - values[used] <= threshold
    return vectors[:, :used] * np.sqrt(values[:used]), bool(split)


def distances(x):
    # Rowwise differences avoid a dense n-by-n-by-k temporary.
    return np.stack([np.linalg.norm(x - point, axis=1) for point in x])


def stress(target, fit):
    i = np.triu_indices_from(target, 1)
    norm = np.linalg.norm(target[i])
    return float(np.linalg.norm((fit - target)[i]) / norm) if norm else None


def neighbors(d, labels, tol):
    output = []
    tolerance = tol * float(d.max())
    for index, row in enumerate(d):
        eligible = np.arange(len(row)) != index
        mask = eligible & (row <= row[eligible].min() + tolerance)
        output.append([label for label, keep in zip(labels, mask) if keep])
    return output


def equal_neighborhood_count(first, second):
    return sum(a == b for a, b in zip(first, second))


def analyze(labels, raw, k=2, spectral_tol=1e-10, neighbor_tol=1e-10):
    n = len(labels)
    if not 1 <= k < n:
        raise ValueError(f"k must be between 1 and {n-1}")
    if not (0 < spectral_tol < 1 and 0 <= neighbor_tol < 1):
        raise ValueError("tolerances require 0 < spectral < 1 and 0 <= neighbor < 1")
    if not np.isfinite(raw).all() or (raw < 0).any():
        raise ValueError("all distances must be finite and nonnegative")
    if not np.array_equal(raw, raw.T) or np.any(raw.diagonal() != 0):
        raise ValueError("matrix must be exactly symmetric with zero diagonal")
    unit = float(raw.max()) or 1.0
    if not np.finfo(float).tiny <= unit * unit <= np.finfo(float).max / n:
        raise ValueError("rescale input units so its squared spectrum is representable")
    d = raw / unit
    value, vectors = decompose(d)
    threshold = spectral_tol * np.abs(value).max()
    c = float(-value[-1]) if value[-1] < -threshold else 0.0
    corrected = np.sqrt(d**2 + 2 * c * (1 - np.eye(n)))
    if c:
        shifted, shifted_vectors = decompose(corrected)
    else:
        shifted, shifted_vectors = value, vectors
    raw_nn = neighbors(d, labels, neighbor_tol)
    corrected_nn = neighbors(corrected, labels, neighbor_tol)
    magnitude = np.abs(value).sum()
    info = {
        "labels": labels, "k": k, "spectral_tol": spectral_tol, "neighbor_tol": neighbor_tol,
        "c": c * unit**2, "raw_spectrum": (value * unit**2).tolist(),
        "lingoes_spectrum": (shifted * unit**2).tolist(),
        "negative_mass_fraction": float(-value[value < -threshold].sum() / magnitude) if magnitude else None,
        "correction_stress_raw": stress(d, corrected),
        "raw_neighbors": raw_nn, "target_neighbors": corrected_nn,
        "raw_distance": raw.tolist(), "target_distance": (corrected * unit).tolist(),
    }
    for method, eig, u, target in (("positive", value, vectors, d),
                                    ("lingoes", shifted, shifted_vectors, corrected)):
        x, split = projection(eig, u, k, spectral_tol)
        full, _ = projection(eig, u, n-1, spectral_tol)
        fit, full_fit = distances(x), distances(full)
        projected_nn = neighbors(fit, labels, neighbor_tol)
        target_nn = raw_nn if method == "positive" else corrected_nn
        preserved = None if split else equal_neighborhood_count(raw_nn, projected_nn)
        target_to_map = None if split else equal_neighborhood_count(target_nn, projected_nn)
        info[method] = {
            "used_axes": x.shape[1], "positive_rank": full.shape[1], "split_eigenspace": split,
            "coordinates": (x * unit).tolist(), "map_distance": (fit * unit).tolist(),
            "map_stress_raw": stress(d, fit), "map_stress_target": stress(target, fit),
            "map_stress_corrected": stress(corrected, fit),
            "full_stress_raw": stress(d, full_fit), "full_stress_target": stress(target, full_fit),
            "full_stress_corrected": stress(corrected, full_fit),
            "neighbors": projected_nn, "raw_neighbor_sets_preserved": preserved,
            "neighbor_counts": {
                "raw_to_method_target": equal_neighborhood_count(raw_nn, target_nn),
                "method_target_to_map": target_to_map,
                "raw_to_map": preserved,
            },
        }
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="CSV: first row and column contain the same labels")
    parser.add_argument("-k", type=int, default=2, help="maximum number of axes (default 2)")
    parser.add_argument("--spectral-tol", type=float, default=1e-10)
    parser.add_argument("--neighbor-tol", type=float, default=1e-10)
    args = parser.parse_args()
    try:
        report = analyze(*read_csv(args.input), args.k, args.spectral_tol, args.neighbor_tol)
        print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, np.linalg.LinAlgError) as exc:
        parser.exit(2, f"ordination: {exc}\n")


if __name__ == "__main__":
    main()
