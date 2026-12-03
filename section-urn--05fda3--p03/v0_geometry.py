"""Independent risk probe. No calls to the estimator or its simulator."""
import numpy as np


def main():
    rng = np.random.default_rng(30102)
    edges = np.array([0, .6, 1.5, 2.4, 3])
    centers = rng.uniform(-3, 3, 80000)
    radii = np.sqrt(9 - centers**2)
    observed = np.histogram(radii, edges)[0] / len(radii)
    expected = -np.diff(np.sqrt(1 - (edges / 3)**2))
    print("single-class observed", observed, "expected", expected)
    print("max abs error", max(abs(expected - observed)), "column sum", expected.sum())
    assert max(abs(expected - observed)) < .01
    assert abs(expected.sum() - 1) < 1e-12
    spheres = rng.choice([1., 3.], 160000)
    z = rng.uniform(-3, 3, len(spheres))
    hits = abs(z) <= spheres
    for cutoff in [0, .8]:
        seen = spheres[hits][np.sqrt(spheres[hits]**2 - z[hits]**2) >= cutoff]
        observed = np.array([(seen == r).mean() for r in [1, 3]])
        expected = np.sqrt(np.array([1, 9]) - cutoff**2)
        expected /= expected.sum()
        print("threshold", cutoff, "visible", len(seen), "observed", observed, "expected", expected)
        assert max(abs(expected - observed)) < .01


if __name__ == "__main__":
    main()
