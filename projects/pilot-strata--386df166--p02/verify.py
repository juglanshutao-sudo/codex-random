"""Independent enumeration of observed subsets for two small finite populations."""
import itertools
import math
import statistics
from study import METHODS, Stratum, allocate, breakdown, exact, population


def brute(capacities, variances, budget):
    if not any(variances):
        variances = [1] * len(capacities)
    feasible = (x for x in itertools.product(*(range(1, n + 1) for n in capacities)) if sum(x) == budget)
    return min(feasible, key=lambda x: (sum(n*n*v/m for n, v, m in zip(capacities, variances, x)), sum(n*n/m for n, m in zip(capacities, x)), tuple(-i for i in x)))


def subsamples(strata, counts):
    return itertools.product(*(itertools.combinations(range(len(layer)), n) for layer, n in zip(strata, counts)))


def direct(strata, budget, p):
    sizes = tuple(map(len, strata))
    residual = [n - p for n in sizes]
    truth = sum(map(sum, strata)) / sum(sizes)
    risks = {}
    for m in METHODS:
        direct_design = m in ("size", "oracle")
        first = 0 if direct_design else p
        squared = []
        for pilots in subsamples(strata, [first] * len(strata)):
            observed = [[layer[i] for i in indices] for layer, indices in zip(strata, pilots)]
            rest = [[z for i, z in enumerate(layer) if i not in indices] for layer, indices in zip(strata, pilots)]
            caps = sizes if direct_design else residual
            variances = [1.0] * len(strata)
            if m == "oracle":
                variances = list(map(statistics.variance, strata))
            if m in ("pilot_neyman", "shrink"):
                variances = list(map(statistics.variance, observed))
                if m == "shrink":
                    target = statistics.mean(variances)
                    second = statistics.mean(x ** 2 for x in variances)
                    dispersion = statistics.pvariance(variances) / second if second else 0
                    factor = 2 / (2 + (p - 1) * dispersion)
                    variances = [target * factor + x * (1 - factor) for x in variances]
            counts = brute(caps, variances, budget - first * len(strata))
            conditional = []
            for chosen in subsamples(rest, counts):
                estimate = sum(sum(obs) + len(rem) * statistics.mean(rem[i] for i in ix)
                               for obs, rem, ix in zip(observed, rest, chosen)) / sum(sizes)
                conditional.append(estimate - truth)
            assert abs(statistics.mean(conditional)) < 1e-12
            squared.append(statistics.mean(e*e for e in conditional))
        risks[m] = statistics.mean(squared)
    return risks


def main():
    strata = [[-1, -1, -1, 2, 2], [1, 1, 1, 1, 1, 9]]
    rows = [Stratum(5, 2, -1, 2), Stratum(6, 1, 1, 9)]
    for b in (6, 7, 9, 11):
        expected = direct(strata, b, 2)
        actual = exact(rows, b, 2)
        difference = max(abs(actual[m] - expected[m]) for m in METHODS)
        assert difference < 1e-11
        print(f"B={b:2d}  five methods  max absolute MSE discrepancy={difference:.2e}")
    cases = 0
    for caps, vs in itertools.product(((2, 4, 5), (1, 2, 8)), ((0, 0, 0), (0, 1, 4), (2, 2, 2))):
        for b in range(len(caps), sum(caps) + 1):
            answer = allocate(caps, vs, b)
            assert tuple(answer) == brute(caps, vs, b)
            cases += 1
    print(f"{cases} bounded integer optima verified by exhaustive search")
    mixed = [Stratum(6, 3, 0, 4), Stratum(12, 1, 0, 7), Stratum(10, 0, 0, 0)]
    permuted = [exact(order, 23, 2)["pilot_neyman"] for order in itertools.permutations(mixed)]
    assert max(permuted) - min(permuted) < 1e-12
    print(f"Six input orders of sparse test: MSE {min(permuted):.9f}..{max(permuted):.9f}")
    rows = population("spike")
    by_group = list(breakdown(rows, 64, 4))
    truth = exact(rows, 64, 4)
    for method in METHODS[2:]:
        miss, hit = [g for g in by_group if g["method"] == method]
        assert math.isclose(miss["probability"], math.comb(198, 4) / math.comb(200, 4))
        assert math.isclose(miss["contribution_to_mse"] + hit["contribution_to_mse"], truth[method])
    print("Last-layer no-hit probability and all three MSE decompositions verified")
    minimum = exact(rows, 12, 2)
    assert len({minimum[m] for m in METHODS[2:]}) == 1
    assert all(x == 0.0 for x in exact(rows, 560, 2).values())
    print("Minimum budget gives equal followup risks; census gives zero for every method")



if __name__ == "__main__":
    main()
