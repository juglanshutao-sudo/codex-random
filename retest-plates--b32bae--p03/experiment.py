"""Generate survey, correlated-batch sensitivity, and paired binary trials."""
import argparse
import csv
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random

from plates import Setup, compare, evaluate

EVIDENCE = Path("evidence")


def save(name, headers, rows):
    with (EVIDENCE/name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(headers.split())
        writer.writerows(rows)


def grid():
    rows = []
    for n,p,capacity in product([24,48,96],["0.01","0.02","0.03","0.08"],[6,12,24]):
        plans, choices = compare(Setup(n,capacity,Fraction(p),tuple(range(1,25)),None))
        tests_k = choices["min_tests"][0]
        plates_k = choices["min_plates"][0]
        by_k = {x.k:x for x in plans}
        delta = by_k[tests_k].plates-by_k[plates_k].plates
        rows.append([n,p,capacity,tests_k,plates_k,float(by_k[tests_k].plates),
                     float(by_k[plates_k].plates),float(delta),int(delta>0)])
    save("grid.csv","items p capacity k_tests k_plates plates_at_k_tests plates_at_k_plates extra_plates strict",rows)


def sensitivity():
    rows = []
    for k in range(1,25):
        for label,conditions in [
            ("iid",[("1","0.03")]),
            ("batch_mix",[("0.8","0.01"),("0.2","0.11")])
        ]:
            metrics = [Fraction(0)]*3
            for weight, p in conditions:
                plan = evaluate(48,12,Fraction(p),k)
                for i,value in enumerate((plan.tests,plan.plates,plan.overflow)):
                    metrics[i] += Fraction(weight)*value
            rows.append([k,label,*[float(v) for v in metrics]])
    save("batch-mixture.csv","k model mean_tests mean_plates overflow_probability",rows)


def random_trials():
    rng = Random(241203)
    rows, summary = [], []
    groups = (1,4,6)
    for trial in range(1,4097):
        # Leftmost character represents item 1, so hex mask can reconstruct the trial.
        bits = "".join("1" if rng.randrange(100) < 3 else "0" for _ in range(48))
        def load(k):
            if k==1:
                return 0
            return sum(len(chunk) for start in range(0,48,k)
                       if "1" in (chunk:=bits[start:start+k]))
        rows.append([trial,format(int(bits,2),"012x"),*[load(k) for k in groups]])
    save("paired-batches.csv","trial defect_mask_hex load_k1 load_k4 load_k6",rows)
    for col,k in enumerate(groups,start=2):
        loads = [row[col] for row in rows]
        plan = evaluate(48,12,Fraction("0.03"),k)
        observed = sum(x>12 for x in loads)
        actual_plates = [plan.first_plates+(x+11)//12 for x in loads]
        summary.append([k,len(rows),observed,observed/len(rows),float(plan.overflow),
                        sum(actual_plates)/len(rows),float(plan.plates)])
    save("paired-summary.csv","k trials overflow_hits observed_rate exact_rate observed_mean_plates exact_mean_plates",summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    grid()
    sensitivity()
    random_trials()
