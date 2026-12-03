"""Reproduce all synthetic decisions and candidate summaries on a fixed grid."""
import argparse
import csv
import json
from itertools import product
from pathlib import Path

from booking import COLUMNS
from model import Scenario, solve

SPEC = Path(__file__).parent / "data" / "grid.json"
KEYS = ("capacity","low","high","p","group","rho","empty","excess")
OUTPUT = ("best","independent_best","best_loss","independent_true_loss","regret","full_loss",
          "best_prob_over","best_expected_over","best_expected_empty")


def grid():
    spec = json.loads(SPEC.read_text())
    for p,g,r,c in product(spec["p"],spec["group"],spec["rho"],spec["excess"]):
        yield Scenario(**spec["fixed"],p=p,group=g,rho=r,excess=c)


def run(dest):
    dest.mkdir(parents=True,exist_ok=True)
    with (dest/"policies.csv").open("w",newline="") as fp,(dest/"candidates.csv").open("w",newline="") as fc:
        policies = csv.DictWriter(fp,fieldnames=[*KEYS,*OUTPUT],lineterminator="\n")
        candidates = csv.DictWriter(fc,fieldnames=[*KEYS,*COLUMNS],extrasaction="ignore",lineterminator="\n")
        policies.writeheader()
        candidates.writeheader()
        for s in grid():
            ctx = {k:getattr(s,k) for k in KEYS}
            r = solve(s)
            selected = r["rows"][r["best"][0]-s.low]
            policies.writerow({**ctx,"best":"|".join(map(str,r["best"])),
                               "independent_best":"|".join(map(str,r["independent_best"])),
                               **{k:r[k] for k in ("best_loss","independent_true_loss","regret")},
                               "full_loss":r["full"]["loss"],"best_prob_over":selected["prob_over"],
                               "best_expected_over":selected["expected_over"],"best_expected_empty":selected["expected_empty"]})
            for row in r["rows"]:
                candidates.writerow({**ctx,**row,"sizes":"|".join(map(str,row["sizes"]))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=SPEC.parent)
    run(parser.parse_args().out)
