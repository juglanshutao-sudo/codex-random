"""Retrospective rank audit; benchmark inputs come from the frozen V1 generator."""
import argparse
import csv
from collections import Counter
from pathlib import Path

from experiment import FAMILIES, dump, instance, write_rows
from optimum import optimize
from roster import stats, compare, read_json


def measure(out, primary):
    with (primary/"trials.csv").open(newline="") as f:
        trials = list(csv.DictReader(f))
    solutions, rows, sums = {}, [], {family:Counter() for family in FAMILIES}
    for trial in trials:
        family = trial["family"]
        seed = int(trial["instance"])
        key = f"{family}-{seed}"
        if key not in solutions:
            graph = instance(family,seed)
            match = optimize(graph)
            metrics = stats(graph,match)
            solutions[key] = dict(assignment=match,matched=metrics["matched"],first=metrics["first"])
        sol = solutions[key]
        if sol["matched"] != int(trial["augment_matched"]):
            raise AssertionError("augment coverage differs from optimum")
        s, a, best = int(trial["serial_first"]), int(trial["augment_first"]), sol["first"]
        if a > best:
            raise AssertionError("augment beat the reported optimum")
        gap = dict(first_loss=s-a, serial_minus_optimal=s-best,
                   unavoidable_loss=max(0,s-best), heuristic_gap=best-a)
        rows.append(dict(family=family,instance=seed,priority=int(trial["priority"]),
                         optimal_coverage=sol["matched"],serial_first=s,augment_first=a,
                         optimal_first=best,**gap))
        counts=sums[family]
        counts.update(gap)
        counts["orders"] += 1
        counts["forced_orders"] += int(s>best)
        counts["avoidable_orders"] += int(a<best)
        if s>a:
            counts["loss_orders"] += 1
            counts["loss_fully_recoverable"] += int(s<=best)
    out.mkdir(parents=True,exist_ok=True)
    dump(out/"optimal-solutions.json",solutions)
    write_rows(out/"rank-gaps.csv",rows)
    dump(out/"rank-gap-summary.json",sums)
    witness = read_json(primary/"counterexample.json")
    chain = {"capacity":dict.fromkeys("ABCDE",1),
             "preferences":dict(zip("01234",[list(s) for s in ("AB","BC","CD","DE","A")]))}
    examples = []
    for label,g,order in [("primary",witness["graph"],witness["comparison"]["priority"]),
                           ("forced-chain",chain,list("01234"))]:
        assignment=optimize(g)
        examples.append(dict(label=label,graph=g,comparison=compare(g,order),
                             optimal=dict(assignment=assignment,metrics=stats(g,assignment))))
    dump(out/"rank-witnesses.json",examples)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary",type=Path,default=Path("evidence"))
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    measure(args.out,args.primary)
