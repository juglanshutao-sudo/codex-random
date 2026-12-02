"""Reproduce all 486 registered datasets and validate full refits by enumeration."""
import csv
from functools import lru_cache
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from influence import TOL, evaluate, stations, winners
from influence_oracle import fit

oracle = lru_cache(maxsize=4096)(fit)


def sequence(values):
    return "|".join(map(str,values))


def new_counts():
    return dict(datasets=0,deletions=0,predictions=0,local_disagreements=0,
                outside_pool=0,stationary=0,maximum_radius=0,
                changed_winner_sets=0,maximum_error=0)


def run(stage):
    summaries = {}
    with (stage / "cases.csv").open("w",newline="") as case_file, (stage/"rankings.csv").open("w",newline="") as rank_file:
        cases, ranks = csv.writer(case_file), csv.writer(rank_file)
        cases.writerow(["weights","responses","delete","original_pool","survivor_indices","full_before","full_after","local_after","exact_score","local_score","maximum_error","outside","radius"])
        ranks.writerow(["weights","responses","full_winners","local_winners"])
        for weights in ((1,1,1,1,1),(1,3,2,4,1)):
            s = new_counts()
            summaries[sequence(weights)] = s
            for ys in product((-2,0,3), repeat=5):
                rows = stations((i,v) for i,v in enumerate(ys) for _ in range(weights[i]))
                results = evaluate(rows)
                first, second = winners(results,"score"), winners(results,"local_score")
                s["datasets"] += 1
                s["changed_winner_sets"] += first != second
                ranks.writerow([sequence(weights),sequence(ys),sequence(first),sequence(second)])
                original = oracle(ys,weights)
                for r in results:
                    idx, before, after, local = zip(*r["changes"])
                    if list(before) != [original[i] for i in idx]:
                        raise ArithmeticError("original fit disagrees with partition oracle")
                    baseline = oracle(tuple(ys[i] for i in idx),tuple(weights[i] for i in idx))
                    if list(after) != baseline:
                        raise ArithmeticError("deleted fit disagrees with partition oracle")
                    pool = r["pool"]
                    cases.writerow([sequence(weights),sequence(ys),r["i"],sequence([pool.start,pool.end-1]),
                                    sequence(idx),sequence(before),sequence(after),sequence(local),
                                    r["score"],r["local_score"],r["error"],r["outside"],r["radius"]])
                    s["deletions"] += 1
                    s["predictions"] += len(idx)
                    s["local_disagreements"] += r["error"]>TOL
                    s["outside_pool"] += r["outside"]>0
                    s["stationary"] += r["score"]==0
                    s["maximum_radius"] = max(s["maximum_radius"],r["radius"])
                    s["maximum_error"] = max(s["maximum_error"],r["error"])
    overall = new_counts()
    for k in overall:
        values = [group[k] for group in summaries.values()]
        overall[k] = max(values) if k.startswith("maximum") else sum(values)
    for s in [*summaries.values(),overall]:
        s["maximum_error"] = str(s["maximum_error"])
    summary = dict(protocol="station-influence-panel/1",tolerance=str(TOL),
                   H2_supported=overall["local_disagreements"]==0,overall=overall,by_weights=summaries)
    (stage/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    return summary


def publish(directory):
    out = Path(directory)
    if out.exists():
        raise ValueError("choose a new panel output directory")
    with TemporaryDirectory(dir=out.parent) as temp:
        stage=Path(temp)/"results"
        stage.mkdir()
        summary = run(stage)
        stage.rename(out)
    return summary
