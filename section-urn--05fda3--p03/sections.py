"""Discrete sphere populations viewed in plane sections. Lengths are radii."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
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
        ratio = np.minimum(self.edges[:, None] / self.radii, 1)
        survival = np.sqrt((1 - ratio) * (1 + ratio))
        self.visibility = survival[0]
        self.columns = -np.diff(survival, axis=0) / self.visibility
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
        if k > 1:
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

    def equivalent_populations(self, prediction):
        """Exact equal-prediction extrema in p. Not a sampling confidence interval."""
        k = len(self.radii)
        # Multiplying out the prediction's common denominator gives linear constraints in p.
        equations = (self.columns - np.asarray(prediction)[:, None]) * normalize(self.weights)
        a_eq = np.vstack((np.ones(k), equations))
        b_eq = np.r_[1., np.zeros(len(prediction))]
        results = []
        for i in range(k):
            objective = np.eye(k)[i]
            pair = []
            for sign in [1, -1]:
                sol = linprog(sign * objective, A_eq=a_eq, b_eq=b_eq,
                              bounds=(0, 1), method="highs")
                if not sol.success:
                    raise RuntimeError(f"equal-prediction bounds failed: {sol.message}")
                pair.append(sol.x.tolist())
            results.append({"radius": float(self.radii[i]), "min": pair[0][i], "max": pair[1][i],
                            "min_population": pair[0], "max_population": pair[1]})
        return results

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
            }, "same_prediction_ranges": self.equivalent_populations(pred)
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
