"""Discrete sphere populations viewed in plane sections. Lengths are radii."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.linalg import qr
from scipy.optimize import linprog, minimize


def tv(a, b):
    return float(np.abs(np.asarray(a) - np.asarray(b)).sum() / 2)


def normalize(values):
    return values / values.sum()


class SectionModel:
    def __init__(self, radii, edges):
        self.radii = np.asarray(radii, dtype=float)
        self.edges = np.asarray(edges, dtype=float)
        for values, label in [(self.radii, "radii"), (self.edges, "edges")]:
            if (values.ndim != 1 or not values.size or not np.isfinite(values).all()
                    or np.any(np.diff(values) <= 0)):
                raise ValueError(f"{label} must be a finite, strictly increasing list")
        if self.radii[0] <= 0 or len(self.edges) < 2 or self.edges[0] < 0:
            raise ValueError("positive radii and at least two nonnegative bin edges required")
        if self.edges[-1] != self.radii[-1]:
            raise ValueError("last edge must equal the maximum sphere radius")
        if self.edges[0] >= self.radii[0]:
            raise ValueError("a class is invisible at this detection threshold; its population fraction cannot be recovered")

        # S(x|R) = sqrt(1-(x/R)^2), clipped to zero beyond the sphere.
        cut = np.minimum(self.edges[:, None], self.radii)
        ratio = cut / self.radii
        survival = np.sqrt(((self.radii - cut) / self.radii) * (1 + ratio))
        self.visibility = survival[0]
        # Rationalize the difference of roots so even tiny first bins survive.
        denominator = survival[:-1] + survival[1:]
        numerator = ((cut[1:] - cut[:-1]) / self.radii) * (ratio[1:] + ratio[:-1])
        self.columns = np.divide(numerator, denominator, out=np.zeros_like(numerator),
                                 where=denominator > 0) / self.visibility
        self.weights = self.radii * self.visibility

    def histogram(self, measurements):
        data = np.asarray(measurements, dtype=float)
        if data.ndim != 1 or not data.size or not np.isfinite(data).all():
            raise ValueError("expected a nonempty vector of finite section radii")
        if (data < self.edges[0]).any() or (data > self.edges[-1]).any():
            raise ValueError("measurements outside the visible range")
        return np.histogram(data, self.edges)[0] / len(data)

    def predict(self, population):
        return self.columns @ normalize(self.weights * np.asarray(population))

    def estimate(self, data):
        target = self.histogram(data)
        k = len(self.radii)
        # Ordered midpoint thresholds, tie assigned to the lower class.
        nearest = np.searchsorted((self.radii[:-1] + self.radii[1:]) / 2, data)
        nearest = np.bincount(nearest, minlength=k) / len(data)
        q = np.ones(k) / k
        if k == 2:
            direction = self.columns[:, 0]-self.columns[:, 1]
            span = np.max(abs(direction))
            if span:
                unit = direction/span
                weight = np.clip(np.dot(unit, target-self.columns[:, 1])/(span*np.dot(unit, unit)), 0, 1)
                q = np.array([weight, 1-weight])
        elif k > 2:
            def objective(x):
                residual = self.columns @ x - target
                return residual @ residual, 2 * self.columns.T @ residual

            sol = minimize(objective, q, jac=True, method="SLSQP", bounds=[(0, 1)] * k,
                           constraints={"type": "eq", "fun": lambda x: x.sum() - 1,
                                        "jac": lambda x: np.ones_like(x)},
                           options={"ftol": 1e-14, "maxiter": 500})
            if not sol.success:
                raise RuntimeError(f"simplex fit failed: {sol.message}")
            q = normalize(np.clip(sol.x, 0, 1))
        return {"nearest": nearest, "size_only": normalize(nearest / self.radii),
                "corrected": normalize(q / self.weights)}

    def equivalent_populations(self, prediction, reference=None):
        """Numerical extrema for exactly equal forward histograms, with witnesses."""
        y = np.asarray(prediction, dtype=float)
        k = len(self.radii)
        if (y.shape != (len(self.edges)-1,) or not np.isfinite(y).all() or
                y.min() < -1e-14 or abs(y.sum()-1) > 1e-12):
            raise ValueError("expected a finite probability vector, one entry per bin")
        if len(y) == 1:
            return self._extrema()
        if k == 1:
            return self._single_population([1.], y)
        if k == 2:
            # An interior edge distinguishes any two distinct radii under this model.
            # Work with the best relative contrast; avoid using 1 - q for a tiny class.
            a, b = self.columns.T
            contrast = abs(a-b) / np.maximum(np.maximum(a, b), np.finfo(float).tiny)
            j = np.argmax(contrast)
            if contrast[j] < 1e-11:
                raise RuntimeError("numerically unresolved: two-class contrast is too small")
            if reference is None:
                q = np.array([(y[j]-b[j])/(a[j]-b[j]), (a[j]-y[j])/(a[j]-b[j])])
                if q.min() < -1e-10:
                    raise ValueError("histogram outside the model")
                reference = normalize(np.maximum(q, 0)/self.weights)
            return self._single_population(reference, y)

        if max(self.weights)/min(self.weights) > 1e7:
            raise RuntimeError("numerically unresolved: excessive visible-class weight ratio")
        equations = (self.columns-y[:, None]) * (self.weights/max(self.weights))
        scales = np.max(abs(equations), axis=1)
        active = scales > 0
        equations = equations[active]/scales[active, None]
        system = np.vstack([np.ones(k), equations])
        rhs = np.r_[1., np.zeros(len(equations))]
        # Remove dependent histogram rows. Reject ambiguous numerical rank.
        _, upper, order = qr(system.T, mode="economic", pivoting=True)
        diag = abs(np.diag(upper)) / abs(upper[0, 0])
        if np.any((diag > 1e-13) & (diag < 1e-8)):
            raise RuntimeError("numerically unresolved: nearly dependent histogram constraints")
        rank = int(np.count_nonzero(diag >= 1e-8))
        # The unnormalized tail-height matrix has entry T(c,R)>0 exactly when
        # R>c. Successive row differences, class normalization and feasible
        # reweighting preserve its rank in the simplex equation system above.
        # The nested supports give a structural upper bound: visit the sparsest
        # row first and match a fresh eligible column whenever one is available.
        structural_bound = 0
        for cut in self.edges[-2::-1]:
            if np.count_nonzero(self.radii > cut) > structural_bound:
                structural_bound += 1
        if rank != structural_bound:
            raise RuntimeError("numerically unresolved: histogram rank lacks a structural certificate")
        keep = order[:rank]
        if rank == k:
            x = np.linalg.solve(system[keep], rhs[keep]) if reference is None else reference
            if np.min(x) < -1e-10:
                raise ValueError("histogram outside the model")
            bounds = self._single_population(normalize(np.maximum(x, 0)), y)
        else:
            bounds = self._extrema(equal=(system[keep], rhs[keep]))
        for row in bounds:
            for key in ("min_population", "max_population"):
                x = row[key]
                if (np.max(abs(system @ x-rhs)) > 2e-8 or tv(self.predict(x), y) > 1e-9):
                    raise RuntimeError("numerically unresolved: forward certificate failed")
        if reference is not None:
            for j, row in enumerate(bounds):
                if not row["min"]-1e-9 <= reference[j] <= row["max"]+1e-9:
                    raise RuntimeError("numerically unresolved: range excludes fitted population")
        return bounds

    def _single_population(self, x, y):
        x = np.asarray(x, dtype=float)
        if (not np.isfinite(x).all() or x.min() < 0 or abs(x.sum()-1) > 1e-10
                or tv(self.predict(x), y) > 1e-10):
            raise ValueError("histogram outside the model or precision insufficient")
        return [self._row(i, x, x) for i in range(len(x))]

    def _row(self, i, lo, hi):
        return {"radius": float(self.radii[i]), "min": float(lo[i]), "max": float(hi[i]),
                "min_population": list(lo), "max_population": list(hi)}

    def _extrema(self, equal=None, upper=None, targets=None):
        k = len(self.radii)
        a_eq, b_eq = equal if equal is not None else (np.ones((1, k)), [1.])
        a_ub, b_ub = upper if upper is not None else (None, None)
        results = []
        for i in range(k) if targets is None else targets:
            pair = []
            for sign in [1, -1]:
                sol = linprog(sign*np.eye(k)[i], A_eq=a_eq, b_eq=b_eq, A_ub=a_ub, b_ub=b_ub,
                              bounds=(0, 1), method="highs",
                              options={"primal_feasibility_tolerance": 1e-10,
                                       "dual_feasibility_tolerance": 1e-10})
                if sol.status == 2:
                    raise ValueError("empty model intersection")
                if not sol.success:
                    raise RuntimeError(f"numerically unresolved: {sol.message}")
                if np.min(sol.x) < -1e-10 or abs(sol.x.sum()-1) > 1e-9:
                    raise RuntimeError("numerically unresolved: invalid witness")
                pair.append(normalize(np.maximum(sol.x, 0)))
            if pair[0][i] > pair[1][i]:
                raise RuntimeError("numerically unresolved: inverted range")
            results.append(self._row(i, *pair))
        return results

    def sampling_range(self, counts, target, alpha=.05):
        """Simultaneous DKW band at the internal edges; returns one target range."""
        c = np.asarray(counts, dtype=float)
        if (c.shape != (len(self.edges)-1,) or not np.isfinite(c).all() or c.min() < 0
                or np.any(c != np.floor(c)) or c.sum() <= 0 or not 0 < alpha < 1
                or not 0 <= target < len(self.radii)):
            raise ValueError("invalid counts, target or alpha")
        if max(self.weights)/min(self.weights) > 1e7:
            raise RuntimeError("numerically unresolved: excessive visible-class weight ratio")
        eps = float(np.sqrt(np.log(2/alpha)/(2*c.sum())))
        empirical = np.cumsum(c)[:-1]/c.sum()
        lo, hi = np.maximum(0, empirical-eps), np.minimum(1, empirical+eps)
        F = np.cumsum(self.columns, axis=0)[:-1]
        A = np.vstack([lo[:, None]-F, F-hi[:, None]]) * (self.weights/max(self.weights))
        scales = np.max(abs(A), axis=1)
        A = A[scales > 0]/scales[scales > 0, None]
        try:
            row = self._extrema(upper=(A, np.zeros(len(A))), targets=[target])[0]
        except ValueError as exc:
            if str(exc) == "empty model intersection":
                return {"status": "empty", "epsilon": eps, "range": None}
            raise
        for key in ("min_population", "max_population"):
            cdf = np.cumsum(self.predict(row[key]))[:-1]
            if np.any(cdf < lo-1e-9) or np.any(cdf > hi+1e-9):
                raise RuntimeError("numerically unresolved: CDF band witness failed")
        return {"status": "feasible", "epsilon": eps, "range": row}

    def report(self, data):
        estimates = self.estimate(data)
        pred = self.predict(estimates["corrected"])
        measured = self.histogram(data)
        return {
            "input_n": len(data), "radii": self.radii.tolist(), "edges": self.edges.tolist(),
            "observed_bin_counts": np.rint(len(data) * measured).astype(int).tolist(),
            "conditional_bin_columns": self.columns.tolist(), "class_visibility": self.visibility.tolist(),
            "visible_class_weights": normalize(estimates["corrected"] * self.weights).tolist(),
            "methods": {
                name: {"number_fractions": p.tolist(), "predicted_bin_fractions": self.predict(p).tolist(),
                       "training_bin_tv": tv(self.predict(p), measured)}
                for name, p in estimates.items()
            }, "same_prediction_ranges": self.equivalent_populations(pred, estimates["corrected"])
        }


def load_radii(path):
    with Path(path).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["section_radius"]:
            raise ValueError("CSV must have the single header section_radius")
        result = []
        for i, row in enumerate(reader, start=2):
            try:
                if None in row:
                    raise ValueError
                result.append(float(row["section_radius"]))
            except (ValueError, TypeError):
                raise ValueError(f"invalid radius in CSV row {i}") from None
        return result


def main():
    parser = argparse.ArgumentParser(description="Infer known-size sphere counts from thin sections")
    parser.add_argument("csv", type=Path, help="UTF-8 single-column CSV: section_radius")
    parser.add_argument("--radii", required=True, help="ascending nominal radii separated by commas")
    parser.add_argument("--edges", required=True, help="ascending bin edges, starting at detection threshold")
    args = parser.parse_args()
    try:
        model = SectionModel([float(x) for x in args.radii.split(",")],
                             [float(x) for x in args.edges.split(",")])
        print(json.dumps(model.report(load_radii(args.csv)), indent=2, allow_nan=False))
    except (ValueError, RuntimeError, OSError) as exc:
        parser.exit(2, f"fit error: {exc}\n")


if __name__ == "__main__":
    main()
