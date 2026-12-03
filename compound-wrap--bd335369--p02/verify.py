"""Independent conditional-convolution and analytic oracles for the saved experiment."""
import csv
import json
import math
import tempfile
from pathlib import Path

from compound import CASES, audit, cutoff, panjer
from run import single, sweep


def convolution_mix(rate, mass, n_limit):
    # Keep the full conditional distribution after n claims; mix only at the end of each step.
    current = [1.0]
    total = [0.] * (n_limit*max(mass) + 1)
    for count in range(n_limit+1):
        poisson = math.exp(-rate) * rate**count / math.factorial(count)
        for j, p in enumerate(current):
            total[j] += poisson*p
        next_row = [0.] * (len(current)+max(mass))
        for a, pa in enumerate(current):
            for b, pb in mass.items():
                next_row[a+b] += pa*pb
        current = next_row
    return total


def verify():
    max_mix_error = max_analytic_error = 0.
    for rate in (1, 6, 12):
        n_limit, bound = cutoff(rate)
        assert 0 < bound < 1e-14
        for mass in CASES.values():
            approx = convolution_mix(rate, mass, n_limit)
            recursive = panjer(rate, mass, len(approx)-1)
            error = max(abs(x-y) for x,y in zip(approx, recursive))
            max_mix_error = max(max_mix_error, error)
            assert error < bound + 5e-15
        ref = panjer(rate, CASES["stride-3"], 3*n_limit)
        for j, p in enumerate(ref):
            m = j//3
            independent = math.exp(-rate)*rate**m/math.factorial(m) if j%3 == 0 else 0.
            max_analytic_error = max(max_analytic_error, abs(independent-p))
    assert max_analytic_error < 5e-15
    for rate, pmf in [(0, {7:1}), (12, {0:1})]:
        _, rows, _ = audit(rate, pmf, 16, 0, 12)
        assert abs(rows[0]["estimate"] - 1) < 2e-15
        assert max(abs(r["estimate"]) for r in rows[1:]) < 2e-15
    # A step larger than L wraps in the phase, but receives its original radius weight.
    case = single(2, {0:.3,19:.7}, 8, 5, 4, 3)
    assert max(abs(r["residual"]) for r in case["buckets"]) < 1e-13
    assert case["inspected"]["reference"] == 0 and case["donors"][1]["source"] == 19
    # A clean temporary reproduction verifies the serialized schema and accepted claims.
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp)
        sweep(output)
        with (output/"grid.csv").open() as handle:
            grid = list(csv.DictReader(handle))
        assert len({(r["case"],r["rate"],r["length"],r["tilt"]) for r in grid}) == 162
        report = json.loads((output/"summary.json").read_text())
        assert report["h1"]["supported"] and report["h2"]
        worst = json.loads((output/"worst.json").read_text())
        assert worst["inspected"]["residual"] == report["worst"]["end_residual"]
    print(f"PASS: max conditional convolution discrepancy {max_mix_error:.3e}")
    print(f"PASS: max analytic stride discrepancy {max_analytic_error:.3e}")


if __name__ == "__main__":
    verify()
