"""Reproduce the fixed paired simulation, exact risks, and every per-trial estimate."""
import argparse
import csv
import gzip
import io
import json
import math
import random
import statistics
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from furnace import estimates, hd_weights, median_weights, risk, worst_percent

SIZES = (5, 11, 21)
CELLS = ((0, 1), (1, 30), (1, 300), (5, 30), (5, 300))
BLOCKS, TRIALS = 16, 512


def csv_table(path, rows):
    with path.open("w", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    cells, block_rows, influence = [], [], []
    with (out/"trials.csv.gz").open("wb") as dest, gzip.GzipFile(
            filename="", fileobj=dest, mode="wb", mtime=0) as packed, io.TextIOWrapper(
                packed, encoding="utf8", newline="") as stream:
        raw = csv.writer(stream, lineterminator="\n")
        raw.writerow(["n", "epsilon_percent", "A", "block", "trial", "contaminated", "median", "hd"])
        for n in SIZES:
            w = hd_weights(n)
            wf = tuple(map(float, w))
            outcomes = defaultdict(list)
            deltas = defaultdict(list)
            for block in range(BLOCKS):
                rng = random.Random(100000*n + block)
                block_losses = defaultdict(list)
                for trial in range(TRIALS):
                    # Draw all uniform values and signs once; each cell reuses them.
                    draws = [(2*rng.random()-1, rng.random(), rng.choice((-1,1))) for _ in range(n)]
                    for pct, amp in CELLS:
                        marked = [u < pct/100 for _, u, _ in draws]
                        sample = [s*amp if hit else x for (x, _, s), hit in zip(draws, marked)]
                        regular, hd = estimates(sample, wf)
                        outcomes[pct, amp].append((regular, hd))
                        block_losses[pct, amp].append(hd**2-regular**2)
                        raw.writerow([n, pct, amp, block, trial, sum(marked), regular, hd])
                for (pct, amp), losses in block_losses.items():
                    delta = statistics.fmean(losses)
                    deltas[pct, amp].append(delta)
                    block_rows.append(dict(n=n, epsilon_percent=pct, A=amp, block=block,
                                           seed=100000*n+block, trials=TRIALS, delta_mse=delta))
            for (pct, amp), paired in outcomes.items():
                med, hd = zip(*paired)
                p = Fraction(pct, 100)
                usual_risk = risk(median_weights(n), p, amp)
                hd_risk = risk(w, p, amp)
                cells.append(dict(n=n, epsilon_percent=pct, A=amp, trials=len(paired),
                                  mse_median=statistics.fmean(x*x for x in med),
                                  mse_hd=statistics.fmean(x*x for x in hd),
                                  delta_mse=statistics.fmean(deltas[pct,amp]),
                                  delta_mcse=statistics.stdev(deltas[pct,amp])/math.sqrt(BLOCKS),
                                  worst1_median=worst_percent(med), worst1_hd=worst_percent(hd),
                                  exact_mse_median=str(usual_risk), exact_mse_hd=str(hd_risk),
                                  exact_delta=str(hd_risk-usual_risk)))
            for amp in (1, 30, 300, 1000000):
                med, hd = estimates([0]*(n-1)+[amp], wf)
                influence.append(dict(n=n, A=amp, median=med, hd=hd, exact_slope=str(w[-1])))
    csv_table(out/"cells.csv", cells)
    csv_table(out/"blocks.csv", block_rows)
    csv_table(out/"one_extreme.csv", influence)
    findings = {
        "H1_clean_exact_delta_negative": all(Fraction(c["exact_delta"]) < 0
                                             for c in cells if c["epsilon_percent"] == 0),
        "H2_small_rare_exact_delta_positive": next(Fraction(c["exact_delta"]) > 0 for c in cells
                                                    if (c["n"], c["epsilon_percent"], c["A"]) == (5,1,300)),
        "H3_empirical_tail_higher_cells_of_six": sum(c["worst1_hd"] > c["worst1_median"]
                                                      for c in cells if c["A"] == 300),
        "replicate_rows": sum(c["trials"] for c in cells)
    }
    (out/"findings.json").write_text(json.dumps(findings, indent=2)+"\n")
    print(json.dumps(findings, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
