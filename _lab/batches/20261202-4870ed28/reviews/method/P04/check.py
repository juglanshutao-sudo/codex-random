"""Refit the frozen raw observations using full indicator matrices and SVD."""
from collections import defaultdict
import csv
import gzip
import json
import math
from pathlib import Path
import statistics
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frozen import cli, frozen, rows


def key(row):
    return int(row["k"]),row["design"],float(row["risk"]),int(row["repeat"])


def full_design(sample, k, adjusted):
    sid = np.array([int(r["subject"])-1 for r in sample])
    per = np.array([int(r["period"])-1 for r in sample])
    tr = np.array([int(r["current"]) for r in sample])
    pred = np.array([int(r["previous"]) if r["previous"] else -1 for r in sample])
    blocks = [np.eye(2*k)[sid],np.eye(k)[per],np.eye(k)[tr]]
    if adjusted:
        blocks.append((pred[:,None] == np.arange(k)).astype(float))
    design = np.column_stack(blocks)
    target = np.zeros(design.shape[1])
    target[3*k],target[4*k-1] = -1,1
    # Estimability requires target membership of the row space of X.
    w = np.linalg.pinv(design.T,rcond=1e-12) @ target
    estimable = np.max(abs(design.T @ w-target)) < 1e-9
    return w if estimable else None


with frozen("P04") as src:
    print("numpy=",np.__version__)
    folder = src/"evidence/study"
    groups = defaultdict(list)
    raw_count=0
    with gzip.open(folder/"observations.csv.gz","rt") as f:
        for r in csv.DictReader(f):
            raw_count += 1
            if r["observed"] == "1":
                groups[key(r)].append(r)
    saved = {(key(r),r["carry"],r["model"]):r for r in rows(folder/"estimates.csv")}
    disagreements = 0
    max_error = 0
    paired = defaultdict(dict)
    summaries = defaultdict(list)
    for group, sample in groups.items():
        k,design,risk,rep = group
        for model in ("omitted","adjusted"):
            w = full_design(sample,k,model=="adjusted")
            for carry in ("zero","spike"):
                row = saved[group,carry,model]
                disagreements += int((w is not None) != bool(int(row["estimable"])))
                if w is None:
                    continue
                response = np.array([float(r["y_"+carry]) for r in sample])
                conditional = np.array([float(r["mean_zero"])+(carry=="spike" and r["previous"]==str(k-1)) for r in sample])
                estimate = float(w @ response)
                error = estimate-1.5
                bias = float(w @ conditional)-1.5
                sd = float(np.linalg.norm(w))
                for keyname,x in (("estimate",estimate),("error",error),("conditional_bias",bias),("noise_sd",sd)):
                    max_error = max(max_error,abs(float(row[keyname])-x))
                summaries[k,design,risk,carry,model].append((bias,error))
                if risk==.2 and carry=="spike" and model=="adjusted":
                    paired[k,rep][design]=error
                if rep==0 and risk==0 and carry=="zero" and model=="omitted":
                    # Reassign the carryover to the first label in the same schedule.
                    prev_first = np.array([int(r["previous"]=="0") for r in sample])
                    print("counterfactual spike on FIRST",k,design,"conditional omitted bias",round(float(w@prev_first),6))
    for row in rows(folder/"summary.csv"):
        group=(int(row["k"]),row["design"],float(row["risk"]),row["carry"],row["model"])
        vals=summaries[group]
        biases,errs=zip(*vals)
        assert len(vals)==int(row["estimable"]) and 128-len(vals)==int(row["unidentified"])
        for keyname,x in (("mean_conditional_bias",statistics.mean(biases)),("mean_error",statistics.mean(errs)),
                          ("rmse",math.sqrt(statistics.mean(e*e for e in errs))),
                          ("bias_mcse",statistics.stdev(errs)/math.sqrt(len(errs)))):
            assert abs(float(row[keyname])-x) < 1e-11
    assert disagreements==0 and max_error<1e-10
    print("raw planned rows=",raw_count,"trials=",len(groups),"estimate rows=",len(saved),
          "estimability disagreements=",disagreements,"largest metric error=",max_error)
    print("independent 32 summary rows match")
    for k in (4,5):
        both=[v for (m,r),v in paired.items() if m==k and len(v)==2]
        print("risk=.2 spike adjusted common estimable repetitions",k,len(both),
              "RMSE cyclic/Williams",*[round(math.sqrt(statistics.mean(x[d]**2 for x in both)),8) for d in ("cyclic","williams")])
    study = cli(src,"run.py","study","--out",src.parent/"risk1","--risks",1,"--repeats",2)
    assert study.returncode==0,study.stderr
    only_first=rows(src.parent/"risk1/summary.csv")
    assert all(int(r["estimable"])==0 for r in only_first)
    print("all 16 cells with risk=1 correctly report unidentifiable contrast for both trials")
