"""Replay the preregistered paired Gaussian experiment and external checkpoints."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
from statistics import NormalDist

import numpy as np

from wedge import Calendar, Frame, MODELS

ROOT = Path(__file__).resolve().parent
NORMAL = NormalDist()
Z = NORMAL.inv_cdf(.975)


def write_csv(path, rows):
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def external():
    rows = []
    for name, rho, cac, effect in [("exchangeable", .14, 1, .25), ("decay", .15, .95, .35)]:
        cal = Calendar({"clusters": list("ABCD"), "periods": 5, "size": 90,
                        "switch": [2,3,4,5], "icc": rho, "decay": cac})
        gone = set()
        previous_pair = []
        full_info = None
        while True:
            frame = Frame(cal, gone)
            result, _ = frame.fit(cal.switch)
            info = result["information"]
            if full_info is None:
                full_info = info
            mu = effect * np.sqrt(info)
            power = NORMAL.cdf(mu-Z) + NORMAL.cdf(-mu-Z) if info else None
            rows.append(dict(correlation=name, removed=len(gone), last_pair=json.dumps(previous_pair),
                             information=info, loss_percent=(1-info/full_info)*100,
                             power_percent=power*100 if power is not None else None))
            if not info:
                break
            candidates = []
            for c,p in frame.cells:
                mate = (3-c, 4-p)
                if (c,p) < mate:
                    pair = [(c,p),mate]
                    remaining, _ = Frame(cal, gone.union(pair)).fit(cal.switch)
                    candidates.append((remaining["information"], pair))
            top = max(v for v,_ in candidates)
            pair = next(pair for v,pair in candidates if abs(v-top) < 1e-9)
            gone.update(pair)
            previous_pair = cal.labels(pair)
    return rows


def simulate(cal, directory):
    n = 4000
    mask = "A shutdown"
    rng = np.random.default_rng(417)
    tau = .25
    base = Frame(cal, cal.masks[mask])
    t = base.p
    x = (t+1 >= np.array(cal.switch)[base.c]).astype(float)
    trends = {"zero": np.zeros(len(t)), "linear": .24*t,
              "quadratic": .08*t**2, "step": .9*(t>=2)}
    innovation = rng.standard_normal((n,len(t)))
    error = innovation @ base.factor.T
    results, estimates, fields = [], [], []
    for model in MODELS:
        fitted, weights = Frame(cal,cal.masks[mask],model).fit(cal.switch)
        for name, drift in trends.items():
            ybar = tau*x + drift
            theta = (error + ybar) @ weights
            bias = float(weights @ drift)
            se = fitted["se"]
            covered = np.abs(theta-tau) <= Z*se
            fraction = float(covered.mean())
            exact = NORMAL.cdf(Z-bias/se) - NORMAL.cdf(-Z-bias/se)
            results.append(dict(mask=mask, time_model=model, trend=name, true_effect=tau,
                                repetitions=n, analytic_bias=bias, observed_bias=theta.mean()-tau,
                                bias_mcse=theta.std(ddof=1)/np.sqrt(n), analytic_se=se,
                                empirical_se=theta.std(ddof=1), analytic_coverage=exact,
                                observed_coverage=fraction, coverage_mcse=np.sqrt(fraction*(1-fraction)/n)))
            estimates.append(theta)
            fields.append(f"{model}.{name}")
    write_csv(directory/"simulation.csv", results)
    # Store each actual cell error so an alternative estimator can use the very same draws.
    headers = [f"error.{cal.names[i]}.p{j+1}" for i,j in base.cells]+fields
    with (directory/"draws.csv.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="ascii", newline="") as text:
                buf = csv.writer(text)
                buf.writerow(["replicate",*headers])
                for i, values in enumerate(np.column_stack([error,*estimates]), 1):
                    buf.writerow([i,*(format(x,".12g") for x in values)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cal = Calendar(json.loads((ROOT/"demo/service.json").read_text()))
    rows = external()
    write_csv(args.out/"paper.csv", rows)
    checkpoints = {"exchangeable": (88.23,82.83,14.60), "decay": (88.78,84.24,12.84)}
    for k,(full,half,loss) in checkpoints.items():
        a,b = [r for r in rows if r["correlation"] == k and r["removed"] in (0,10)]
        errors = [abs(a["power_percent"]-full), abs(b["power_percent"]-half), abs(b["loss_percent"]-loss)]
        if max(errors) > .03:
            raise ValueError(f"published checkpoint mismatch for {k}: {errors}")
    simulate(cal,args.out)
    print("6 published checkpoints within 0.03 percentage points; 4000 paired replicates written.")


if __name__ == "__main__":
    main()
