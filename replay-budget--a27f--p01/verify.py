"""Run finite exhaustive checks, independent optimizers and numeric-gradient checks."""
from itertools import combinations, product
from math import isclose
from engine import INITIAL, execute, reference, static_actions
from oracle import binomial_forward, shortest_forward
from planner import METHODS, plan

def verify():
    comparisons = oracle_cases = uniform = 0
    for n in range(1, 7):
        for weights in map(list, product((1, 3), repeat=n)):
            loss, gradient = reference(weights)
            eps = 1e-6
            fd = (reference(weights, INITIAL + eps)[0] - reference(weights, INITIAL - eps)[0]) / (2 * eps)
            assert isclose(gradient, fd, rel_tol=1e-8, abs_tol=1e-9)
            for b in range(min(n, 3)):
                exact = shortest_forward(weights, b)
                brute_static = min(execute(weights, b, static_actions(n, cuts)).replay
                                   for cuts in combinations(range(1, n), b))
                oracle_cases += 1
                for method in METHODS:
                    p = plan(weights, b, method)
                    r = execute(weights, b, p.actions)
                    assert (r.loss, r.gradient) == (loss, gradient)
                    assert r.replay == p.predicted_replay and r.peak <= b
                    if method == "nested":
                        assert r.forward == exact, (weights, b, r.forward, exact)
                    if method == "static":
                        assert r.replay == brute_static
                    comparisons += 1
    for n in range(1, 37):
        for b in range(min(n, 7)):
            p = plan([1] * n, b, "nested")
            assert p.predicted_replay + n == binomial_forward(n, b), (n, b)
            uniform += 1
    print(f"Nonlinear run + budget + predicted cost checks: {comparisons}")
    print(f"Unrestricted shortest-path and static exhaustive cases: {oracle_cases} each")
    print(f"Independent homogeneous binomial formula checks: {uniform}")


if __name__ == "__main__":
    verify()
