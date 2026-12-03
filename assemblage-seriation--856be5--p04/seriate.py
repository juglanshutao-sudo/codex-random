#!/usr/bin/env python3
"""Small-matrix occurrence seriation, simulation and numerical replication."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
from tempfile import mkdtemp
from itertools import combinations
from statistics import mean, median

from model import Matrix, canonical, exact, generate, greedy, order_distance, orient, score


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def csvrows(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=fields)
        out.writeheader()
        out.writerows(rows)


def bundle(path, writer):
    if path.exists():
        raise ValueError(f"destination already exists: {path} (choose a new directory)")
    path.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(mkdtemp(prefix=".seriation-", dir=path.parent))
    try:
        writer(stage)
        if path.exists():
            raise ValueError(f"destination already exists: {path}")
        stage.rename(path)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def estimate(m, anchor=None, truth=None):
    if anchor and (len(set(anchor))!=2 or not set(anchor)<=set(m.rows)):
        raise ValueError("anchor requires two distinct assemblage IDs present in the matrix")
    if truth is not None and (not isinstance(truth,list) or not all(isinstance(x,str) for x in truth)
                              or len(truth)!=len(m.rows) or set(truth)!=set(m.rows)):
        raise ValueError("truth must be a JSON array containing each assemblage ID once")
    best, solutions = exact(m)
    baseline = greedy(m)
    rep = solutions[0]
    result = {"assemblages":len(m.rows),"types":len(m.types),"minimum_gaps":best,
              "classes":len(solutions),"representative":orient(rep,anchor) if anchor else rep,
              "baseline":orient(baseline,anchor) if anchor else baseline,"baseline_gaps":score(m,baseline),
              "selection":"lexicographic canonical representative; truth excluded",
              "anchor":anchor,"direction":"externally anchored" if anchor else "undetermined"}
    if truth is not None:
        result.update(truth=truth, exact_distance=order_distance(rep,truth),
                      greedy_distance=order_distance(baseline,truth),
                      truth_is_optimal=canonical(truth) in solutions)
    return result, solutions


def export(m, result, solutions, directory, extra=None):
    from figures import matrix_plot
    m.write(directory/"matrix.csv")
    dump(directory/"result.json",result)
    if extra is not None:
        dump(directory/"scenario.json",extra)
    anchor = result["anchor"]
    with (directory/"candidates.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerow(["class", *(f"rank{i+1}" for i in range(len(m.rows)))])
        for i,seq in enumerate(solutions,1):
            writer.writerow((i, *(orient(seq,anchor) if anchor else seq)))
    pairlist = list(combinations(sorted(m.rows),2))
    counts = {p:0 for p in pairlist}
    if anchor:
        for seq in solutions:
            rank={x:i for i,x in enumerate(orient(seq,anchor))}
            for a,b in pairlist:
                counts[a,b]+=rank[a]<rank[b]
    pairs=[]
    for a,b in pairlist:
        y=counts[a,b] if anchor else len(solutions)
        total=len(solutions) if anchor else len(solutions)*2
        pairs.append(dict(first=a,second=b,first_before_second=y,orders=total,
                          status=("undirected" if not anchor else "always" if y==total else
                                  "never" if y==0 else "varies")))
    csvrows(directory/"pairs.csv",pairs[0].keys(),pairs)
    matrix_plot(m,result["representative"],result["minimum_gaps"],len(solutions),directory,bool(anchor))


def run_study(directory):
    from figures import study_plot
    rows=[]
    examples={}
    with (directory/"trials.jsonl").open("w",encoding="utf-8") as out:
        for width in ("short","long"):
            for fn,fp in ((0,0),(.18,0),(0,.12),(.18,.12)):
                records=[]
                for seed in range(40):
                    m,truth,intervals=generate(seed,width,fn,fp)
                    res,sols=estimate(m,truth=truth)
                    delta=res["exact_distance"]-res["greedy_distance"]
                    row=dict(seed=seed,width=width,fn=fn,fp=fp,intervals=intervals,
                             input=list(m.rows.items()),type_names=m.types,delta=delta,**res)
                    out.write(json.dumps(row,separators=(",",":"))+"\n")
                    records.append(row)
                    if delta > 0:
                        example = m,res,sols,dict(seed=seed,width=width,fn=fn,fp=fp,intervals=intervals)
                        examples.setdefault("counterexample", example)
                        if fn or fp:
                            examples.setdefault("perturbed-counterexample", example)
                rows.append(dict(width=width,fn=fn,fp=fp,n=len(records),
                    exact_mean=mean(r["exact_distance"] for r in records),
                    greedy_mean=mean(r["greedy_distance"] for r in records),delta_mean=mean(r["delta"] for r in records),
                    exact_wins=sum(r["delta"]<0 for r in records),ties=sum(r["delta"]==0 for r in records),
                    greedy_wins=sum(r["delta"]>0 for r in records),median_classes=median(r["classes"] for r in records),
                    truth_optima=sum(r["truth_is_optimal"] for r in records)))
    csvrows(directory/"summary.csv",rows[0].keys(),rows)
    for label, counter in examples.items():
        target=directory/label
        target.mkdir()
        m,res,sols,extra=counter
        export(m,res,sols,target,extra)
    study_plot(rows,directory)


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    cmds=p.add_subparsers(dest="cmd",required=True)
    solve=cmds.add_parser("solve",help="infer a sequence from a binary CSV")
    solve.add_argument("matrix",type=Path)
    solve.add_argument("--truth",type=Path,help="optional external evaluation, JSON array")
    solve.add_argument("--anchor",nargs=2,metavar=("EARLIER","LATER"))
    gen=cmds.add_parser("simulate",help="generate a 7-assemblage trial and compare both estimators")
    gen.add_argument("--seed",type=int,default=0)
    gen.add_argument("--width",choices=("short","long"),default="short")
    gen.add_argument("--types",type=int,default=12)
    gen.add_argument("--fn",type=float,default=0)
    gen.add_argument("--fp",type=float,default=0)
    for c in (solve,gen):
        c.add_argument("--out",type=Path,help="new output folder for JSON, CSV tables and PNG")
    study=cmds.add_parser("study",help="rerun all 320 predeclared trials")
    study.add_argument("--out",type=Path,required=True)
    return p


def main():
    p=parser()
    a=p.parse_args()
    try:
        if a.cmd=="study":
            bundle(a.out,run_study)
            print(a.out/"summary.csv")
            return
        if a.cmd=="solve":
            matrix=Matrix.read(a.matrix)
            truth=json.loads(a.truth.read_text(encoding="utf-8")) if a.truth else None
            res,sols=estimate(matrix,a.anchor,truth)
            scenario=None
        else:
            if not 1<=a.types<=128 or not 0<=a.fn<=1 or not 0<=a.fp<=1:
                raise ValueError("types must be 1–128 and flip rates finite values between 0 and 1")
            matrix,truth,intervals=generate(a.seed,a.width,a.fn,a.fp,a.types)
            res,sols=estimate(matrix,truth=truth)
            scenario=dict(seed=a.seed,width=a.width,fn=a.fn,fp=a.fp,types=a.types,intervals=intervals)
        if a.out:
            bundle(a.out,lambda d: export(matrix,res,sols,d,scenario))
        print(json.dumps(res,ensure_ascii=False,indent=2))
    except (ValueError, OSError, csv.Error, ImportError) as error:
        p.exit(2,f"seriation: {error}\n")


if __name__=="__main__":
    main()
