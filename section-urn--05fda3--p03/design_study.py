"""Run the registered one-cut designs and independently audit their endpoint witnesses."""
import argparse
import csv
from decimal import Decimal as D, localcontext
import json
from pathlib import Path

import numpy as np

from plan import analyze, width
from sections import SectionModel
from study import simulate


def chord_cdf(radii, edges, population):
    """Independent 55-digit geometry: actual visible center-height widths."""
    with localcontext() as ctx:
        ctx.prec = 55
        r = list(map(lambda x: D(str(x)), radii))
        p = list(map(lambda x: D(str(x)), population))
        def tail(edge):
            e = D(str(edge))
            return sum(v * max(D(0), (a-e)*(a+e)).sqrt() for v, a in zip(p, r))
        visible = tail(edges[0])
        return np.array([float(1-tail(edge)/visible) for edge in edges[1:-1]])


def certify(row, radii, edges, wanted_cdf, tolerance, target):
    largest = 0.
    for field, bound in [("min_population", "min"), ("max_population", "max")]:
        p = np.asarray(row[field])
        if (np.min(p)<0 or abs(np.sum(p)-1)>1e-10 or abs(p[target]-row[bound])>1e-10
                or row["max"] < row["min"]):
            raise AssertionError("invalid population certificate")
        difference = abs(chord_cdf(radii, edges, p)-wanted_cdf)
        largest = max(largest, np.max(difference, initial=0))
    if largest > tolerance+1e-9:
        raise AssertionError("independent chord calculation rejects a witness")
    return largest


def write_rows(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(config, output):
    output.mkdir(parents=True, exist_ok=True)
    result = analyze(config)
    (output/"result.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    radii, edges, target = config["radii"], config["edges"], config["radii"].index(config["target_radius"])
    error = 0.
    exact_rows = []
    plans = result["conditional_plans"]
    for si, plan in enumerate(plans):
        for cut, e, y, row, gain in [
                (None, edges, plan["base_fractions"], plan["base_range"], 0.),
                *((d["cut"], d["edges"], d["bin_fractions"], d["range"], d["gain_in_width"])
                  for d in plan["candidates_by_gain"])]:
            delta = certify(row, radii, e, np.cumsum(y)[:-1], 0., target)
            error = max(error, delta)
            exact_rows.append(dict(scenario=si, cut=cut, minimum=row["min"], maximum=row["max"],
                                   width=width(row), gain=gain, witness_cdf_error=delta))
        by_cut = {r["cut"]:r for r in exact_rows if r["scenario"] == si}
        print(f"scenario {si}: base={by_cut[None]['width']:.6f}, best gain={by_cut[1]['gain']:.6f}, "
              f"midpoint gain={by_cut[1.4]['gain']:.6f}, redundant gain={by_cut[2.5]['gain']:.3g}")
        assert abs(by_cut[2.5]["gain"]) < 1e-7
    write_rows(output/"exact.csv", exact_rows)
    print(f"24 exact endpoint certificates: maximum independent CDF error {error:.3g}")

    # The most helpful candidate is selected in the stated scenario before any finite data.
    best = plans[0]["candidates_by_gain"][0]["cut"]
    truth = config["scenarios"][0]
    rows = []
    summaries = []
    for n in [200, 2000]:
        for rep in range(24):
            data = simulate(np.random.default_rng([34203,n,rep]),radii,truth,n,edges[0])
            base_width = None
            for label, cut in [("base", None), ("midpoint", 1.4), ("scenario_best", best), ("upper_split", 2.5)]:
                e = sorted(edges + ([cut] if cut is not None else []))
                counts = np.histogram(data, e)[0]
                assessment = SectionModel(radii,e).sampling_range(counts,target)
                row = assessment["range"]
                record = dict(n=n, repeat=rep, design=label, cut=cut, counts=json.dumps(counts.tolist()),
                              status=assessment["status"], epsilon=assessment["epsilon"], minimum=None,
                              maximum=None, width=None, truth_covered=0, min_population=None,
                              max_population=None, max_endpoint_cdf_distance=None)
                if row is not None:
                    dist = certify(row,radii,e,np.cumsum(counts)[:-1]/n,assessment["epsilon"],target)
                    record.update(minimum=row["min"], maximum=row["max"], width=width(row),
                                  truth_covered=int(row["min"]-1e-9 <= truth[target] <= row["max"]+1e-9),
                                  min_population=json.dumps(row["min_population"]),
                                  max_population=json.dumps(row["max_population"]), max_endpoint_cdf_distance=dist)
                    if label == "base":
                        base_width = width(row)
                    elif base_width is None or width(row) > base_width+1e-8:
                        raise AssertionError("adding a CDF constraint expanded the feasible region")
                rows.append(record)
        for label in ["base", "midpoint", "scenario_best", "upper_split"]:
            group = [r for r in rows if r["n"] == n and r["design"] == label]
            widths = [r["width"] for r in group if r["status"] == "feasible"]
            summary = dict(n=n, design=label, feasible=len(widths), covered=sum(r["truth_covered"] for r in group),
                           repeats=len(group), mean_width=np.mean(widths) if widths else None)
            summaries.append(summary)
            print(n, label, summary)
    write_rows(output/"finite.csv",rows)
    write_rows(output/"finite-summary.csv",summaries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("examples/design"))
    args = parser.parse_args()
    run(json.loads(Path("examples/design/report.json").read_text()), args.out)
