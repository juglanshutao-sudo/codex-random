"""Reproduce the core mathematical and distributional risk check."""
import json
import random
from collections import Counter
from model import CELLS, FIXTURES, expected_gain_line, sampler


def main():
    errors = []
    for fixture in FIXTURES:
        for rho in (-.16, 0, .16):
            modified = fixture.low_probabilities(rho)
            d = [q-p for q,p in zip(modified, fixture.base)]
            errors.extend(abs(value) for value in (sum(d), d[0]+d[1], d[2]+d[3],
                                                   d[0]+d[2], d[1]+d[3]))
    assert max(errors) < 1e-12
    fixture = FIXTURES[3]
    draw = sampler(fixture, -.16)
    rng = random.Random(4139)
    outcomes = Counter(draw(rng) for _ in range(100_000))
    errors_sd = []
    for cell, p in zip(CELLS, fixture.low_probabilities(-.16)):
        errors_sd.append((outcomes[cell]/100_000-p)/(p*(1-p)/100_000)**.5)
    assert max(map(abs, errors_sd)) < 5
    offset, slope = expected_gain_line(-.16)
    assert offset <= 0 < offset-.16*slope and offset+.16*slope < 0
    print(json.dumps({"mass_and_marginal_max_abs_error": max(errors),
                      "fixture": [fixture.home, fixture.away], "rho": -.16,
                      "samples": 100000, "seed": 4139, "low_cell_standard_errors": errors_sd,
                      "max_observed_goal": max(max(x) for x in outcomes),
                      "known_rho_expected_gain": {str(r): offset+r*slope for r in (-.16, 0, .16)}},
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
