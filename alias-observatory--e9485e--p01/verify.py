"""Run regression tests, validate every reported statistic, optionally regenerate every trial."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import holdout
from experiment import CONDITIONS, POLICIES, run, summarize, trial

ROOT=Path(__file__).resolve().parent
EVIDENCE=ROOT/"evidence/v1"


def compare(expected,actual,path="root"):
    if isinstance(expected,dict):
        if set(expected) != set(actual):
            raise AssertionError(f"keys differ at {path}")
        for key, value in expected.items():
            compare(value,actual[key],f"{path}/{key}")
    elif isinstance(expected,(list,float)):
        np.testing.assert_allclose(expected,actual,atol=1e-9,rtol=1e-9,err_msg=path)
    elif expected != actual:
        raise AssertionError(f"{path}: {expected} != {actual}")


def read_raw(path):
    with gzip.open(path,"rt",encoding="utf-8",newline="") as f:
        for record in csv.DictReader(f):
            yield {k:(int(v) if k=="seed" else v if k in ("policy","condition") else float(v))
                   for k,v in record.items()}


def verify(full=False):
    subprocess.run([sys.executable,"-m","unittest","-v","test_observatory"],cwd=ROOT,check=True)
    raw=list(read_raw(EVIDENCE/"trials.csv.gz"))
    summary=json.loads((EVIDENCE/"summary.json").read_text())
    assert (summary["first_seed"],summary["trials_per_condition"]) == (41000,512)
    assert len(raw)==len(CONDITIONS)*512*len(POLICIES)
    for condition in CONDITIONS:
        records=[r for r in raw if r["condition"]==condition]
        expected_keys={(s,p) for s in range(41000,41512) for p in POLICIES}
        assert {(r["seed"],r["policy"]) for r in records}==expected_keys
        compare(summary["conditions"][condition],summarize(records),condition)
        for seed in (41000,41009,41511):
            for record,new in zip([r for r in records if r["seed"]==seed],trial(seed,condition),strict=True):
                compare(record,new)
    ci=summary["conditions"]["nominal"]["paired_ci95"]
    assert ci[0] < .1 < ci[1] and summary["nominal_10pp_hypothesis"]=="inconclusive"
    pilot=subprocess.check_output([sys.executable,str(ROOT/"evidence/v0/probe.py")],text=True)
    assert pilot==(ROOT/"evidence/v0/stdout.txt").read_text()
    holdout_dir=ROOT/"evidence/v3"
    saved=json.loads((holdout_dir/"summary.json").read_text())
    with (holdout_dir/"pairs.csv").open(newline="") as file:
        holdout_rows=list(csv.DictReader(file))
    assert len(holdout_rows)==4096
    compare(saved,holdout.summarize(holdout_rows))
    strong=saved["exploratory_v1_edge_comparison"]
    assert (strong["wins"],strong["losses"],strong["ties"])==(47,42,423)
    if full:
        with TemporaryDirectory() as tmp:
            compare(saved,holdout.run(Path(tmp)))
            with (Path(tmp)/"pairs.csv").open(newline="") as file:
                assert holdout_rows==list(csv.DictReader(file))
        with TemporaryDirectory() as tmp:
            result=run(Path(tmp))
            compare(summary,result)
            for row,new in zip(raw,read_raw(Path(tmp)/"trials.csv.gz"),strict=True):
                compare(row,new)
    print(f"{len(raw)} strategy trajectories verified; every aggregate matches. {len(holdout_rows)} holdout pairs verified.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full",action="store_true")
    verify(parser.parse_args().full)
