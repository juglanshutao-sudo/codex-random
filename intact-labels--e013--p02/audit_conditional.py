"""Audit conditional outputs with integer arithmetic on the stored float values."""
import argparse
from bisect import bisect_left
from collections import Counter
import csv
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path

import numpy as np


def integer_oracle(values):
    ratios = [float(v).as_integer_ratio() for v in values]
    denominator = max(d for _,d in ratios)
    x = [num*(denominator//den) for num,den in ratios]
    total = sum(x)
    pairs = [a+b for a,b in zip(x[::2],x[1::2])]
    actual = [abs(2*sum(group)-total) for group in combinations(pairs,4)]
    reference = sorted(abs(2*sum(group)-total) for group in combinations(x,8))
    ordered = sorted(actual)
    return [(v/(8*denominator),70-bisect_left(ordered,v),12870-bisect_left(reference,v)) for v in actual]


def validate(directory, source):
    summary = json.loads((directory/"summary.json").read_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == summary["source_sha256"]
    assert summary["denominator"] == 70
    with np.load(source) as z:
        rho_list, data = z["rhos"].tolist(), z["y"]
    groups = list(combinations(range(8),4))
    total_cases = 0
    case_keys = {(rho,form) for rho in summary["rhos"] for form in summary["forms"]}
    seen_keys = set()
    with (directory/"assignments.csv").open() as af, (directory/"fixed_cases.csv").open() as cf:
        a, c = csv.DictReader(af), csv.DictReader(cf)
        for s in summary["strata"]:
            rho, form = s["rho"], s["form"]
            key = (rho,form)
            assert key in case_keys and key not in seen_keys
            seen_keys.add(key)
            assert set(s["reject_sign_histogram"]) == {"cluster_matched","person_matched","cluster_nominal","person_nominal"}
            hists = {k:Counter() for k in s["reject_sign_histogram"]}
            for rep in summary["reps"]:
                values = data[rho_list.index(rho),rep].ravel().tolist()
                if form == "rounded":
                    values = [round(v) for v in values]
                elif form == "binary":
                    values = [int(v >= 0) for v in values]
                else:
                    assert form == "continuous"
                oracle = integer_oracle(values)
                for i, (v,ct,pt) in enumerate(oracle):
                    row = next(a)
                    assert (float(row["rho"]),int(row["rep"]),row["form"]) == (rho,rep,form)
                    assert int(row["assignment"]) == i and tuple(map(int,row["treated"].split())) == groups[i]
                    assert math.isclose(float(row["abs_difference"]),v,rel_tol=1e-12,abs_tol=1e-14)
                    assert (int(row["cluster_tail"]),int(row["person_tail"])) == (ct,pt)
                case = next(c)
                assert (float(case["rho"]),int(case["rep"]),case["form"]) == (rho,rep,form)
                assert int(case["distinct_outcomes"]) == len(set(values))
                assert int(case["min_cluster_tail"]) == min(v[1] for v in oracle)
                assert int(case["min_person_tail"]) == min(v[2] for v in oracle)
                for k,h in hists.items():
                    method, cutoff = k.split("_")
                    index, space = (1,70) if method=="cluster" else (2,12870)
                    num, den = (2,70) if cutoff=="matched" else (1,20)
                    count = sum(row[index]*den <= space*num for row in oracle)
                    assert count == int(case[k])
                    h[str(count)] += 1
                total_cases += 1
            assert {k:dict(h) for k,h in hists.items()} == s["reject_sign_histogram"]
        assert next(a,None) is None and next(c,None) is None and case_keys == seen_keys
    return {"fixed_cases_checked":total_cases,"all_70_assignments_per_case":total_cases*70,
            "tail_mismatches":0,"histograms_checked":len(seen_keys)*4}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory",nargs="?",type=Path,default=Path("evidence/v3"))
    ap.add_argument("--source",type=Path,default=Path("evidence/v1/outcomes.npz"))
    args = ap.parse_args()
    print(json.dumps(validate(args.directory,args.source),indent=2))
