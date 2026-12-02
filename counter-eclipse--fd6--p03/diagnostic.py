"""Generate the exploratory exact-likelihood design table and simulation check."""
import argparse
from collections import Counter
from itertools import accumulate
import json
import math
from pathlib import Path

from counter import exposure, seed_for
from likelihood import count_pmf, design, matched_rates, risk
from study import HIGH, write_csv


def run(out):
    path = Path(out)
    path.mkdir(parents=True, exist_ok=True)
    designs = [design(t, a) for t in (10, 30, 100, 1000) for a in (.15,.35,.70)]
    write_csv(path / "design-risk.csv", designs)
    t, a, runs = 16, .35, 4000
    pmfs = [count_pmf(r, t) for r in matched_rates(a)]
    rows, checks = [], []
    observed_wrong = 0
    for i, x in enumerate((.5, HIGH)):
        histogram = Counter()
        for j in range(runs):
            n, _ = exposure(x*a, 1, t, t, "prolongable", seed_for("finite-law", i, j))
            histogram[n] += 1
        predicted = list(map(float, pmfs[i]))
        empirical = [histogram[k]/runs for k in range(len(predicted))]
        cdf_difference = max(abs(p-q) for p,q in zip(accumulate(predicted),accumulate(empirical)))
        for n, p in enumerate(predicted):
            call_high = pmfs[1][n] > pmfs[0][n]
            observed_wrong += histogram[n] * (call_high != bool(i))
            rows.append(dict(x=x, duration=t, transmission=a, n=n, theoretical_p=p,
                             observed=histogram[n], seeds=runs, call="high" if call_high else "low"))
        checks.append(dict(x=x, maximum_cdf_difference=cdf_difference))
    write_csv(path / "likelihood-check.csv", rows)
    evidence = dict(seeds_per_flux=runs, cdf_checks=checks,
                    per_flux_dkw_99_bound=math.sqrt(math.log(200)/(2*runs)),
                    equal_prior_predicted_risk=float(risk(*pmfs)),
                    empirical_wrong=observed_wrong, empirical_n=2*runs)
    (path / "likelihood-check.json").write_text(json.dumps(evidence,indent=2)+"\n")
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.out), indent=2))
