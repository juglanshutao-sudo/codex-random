"""Finite-time sampling on two cliques. Run 'experiment' or replay a 'trace'."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import random
import statistics
import sys

GRAPHS = ("doorway", "complete")
METHODS = ("local", "mixed")
TIMES = (64, 256, 1024)
REPLICATES = 96


def simulate(graph, size, ratio, method, seed, times, emit=None):
    """Propose and accept one candidate per step, caching the current weight."""
    n = 2 * size
    neighbors = []
    for x in range(n):
        if graph == "complete":
            neighbors.append([y for y in range(n) if y != x])
        else:
            group = range((x // size)*size, (x // size + 1)*size)
            local = [y for y in group if y != x]
            if x % size == 0:
                local.append(size - x)
            neighbors.append(local)
    weights = [(1 + x % size) * (ratio if x >= size else 1) for x in range(n)]
    init = random.Random(f"dc-v1:init:{size}:{seed}")
    # Draw from the exact integer masses of the conditional left distribution.
    ticket = init.randrange(size * (size + 1) // 2)
    start = next(j for j in range(size) if ticket < (j+1)*(j+2)//2)
    rng = random.Random(f"dc-v1:steps:{graph}:{size}:{ratio}:{method}:{seed}")
    x, weight = start, weights[start]
    right_visits = crossings = accepted = global_proposals = weight_reads = 0
    snapshots = {}
    for t in range(1, max(times) + 1):
        old = x
        independent = method == "mixed" and rng.randrange(8) == 0
        y = rng.randrange(n) if independent else rng.choice(neighbors[x])
        proposal_weight = weights[y]
        weight_reads += 1
        odds = proposal_weight / weight
        if not independent:
            odds *= len(neighbors[x]) / len(neighbors[y])
        accepted_move = rng.random() < min(1.0, odds)
        if accepted_move:
            x, weight = y, proposal_weight
        accepted += accepted_move
        global_proposals += independent
        crossings += (old >= size) != (x >= size)
        right_visits += x >= size
        if emit is not None:
            emit(dict(t=t, before=old, branch="uniform" if independent else "local",
                      proposal=y, accepted=int(accepted_move), after=x,
                      right_visits=right_visits, crossings=crossings))
        if t in times:
            snapshots[t] = dict(start=start, final=x, attempts=t, target_reads=weight_reads,
                                accepted=accepted, global_proposals=global_proposals,
                                right_visits=right_visits, crossings=crossings)
    return snapshots


def transition(graph, m, r, method):
    """Build an independent row kernel from symmetric stationary pair flows."""
    n = 2*m
    mass = [j for j in range(1, m+1)] + [r*j for j in range(1, m+1)]
    degree = [n-1 if graph == "complete" else m-1 + (i % m == 0) for i in range(n)]
    global_share = 0.125 if method == "mixed" else 0
    matrix = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i+1, n):
            adjacent = graph == "complete" or i//m == j//m or (i, j) == (0, m)
            flow = global_share * min(mass[i], mass[j]) / n
            if adjacent:
                flow += (1-global_share)*min(mass[i]/degree[i], mass[j]/degree[j])
            matrix[i][j], matrix[j][i] = flow/mass[i], flow/mass[j]
    for i, row in enumerate(matrix):
        row[i] = 1 - math.fsum(row)
    return matrix, [w/sum(mass) for w in mass]


def oracle(graph, m, r, method, times):
    matrix, target = transition(graph, m, r, method)
    n = 2*m
    law = [v/sum(target[:m]) for v in target[:m]] + [0.0]*m
    crossing_rate = [sum(row[m:] if i<m else row[:m]) for i,row in enumerate(matrix)]
    columns = list(zip(*matrix))
    right = crosses = 0.0
    reports = {}
    for step in range(1, max(times)+1):
        crosses += sum(p*q for p,q in zip(law, crossing_rate))
        law = [sum(p*q for p,q in zip(law, column)) for column in columns]
        right += sum(law[m:])
        if step in times:
            reports[step] = dict(expected_occupancy=right/step, expected_crossings=crosses,
                                 expected_bias=right/step-r/(1+r),
                                 terminal_tv=sum(abs(law[i]-target[i]) for i in range(n))/2)
    return reports


class Rows:
    def __init__(self, stream):
        self.stream, self.writer = stream, None

    def __call__(self, row):
        if self.writer is None:
            self.writer = csv.DictWriter(self.stream, fieldnames=list(row), lineterminator="\n")
            self.writer.writeheader()
        self.writer.writerow(row)


def experiment(out):
    out.mkdir(parents=True, exist_ok=True)
    primary = {}
    with (out/"chains.csv").open("w", newline="") as raw, (out/"summary.csv").open("w", newline="") as grouped:
        put, report = Rows(raw), Rows(grouped)
        for graph,m,r,method in itertools.product(GRAPHS,(6,12,24),(1,4),METHODS):
            exact = oracle(graph,m,r,method,TIMES)
            sample = {t: [] for t in TIMES}
            key = dict(graph=graph, m=m, r=r, method=method)
            for seed in range(REPLICATES):
                for t,row in simulate(graph,m,r,method,seed,TIMES).items():
                    put(dict(**key, seed=seed, t=t, **row))
                    sample[t].append((row["right_visits"]/t, row["crossings"]))
            for t, pairs in sample.items():
                occ, counts = zip(*pairs)
                group = dict(**key,t=t,target_right=r/(1+r),**exact[t],chains=len(pairs),
                             observed_occupancy=statistics.mean(occ),
                             occupancy_se=statistics.stdev(occ)/math.sqrt(len(occ)),
                             observed_crossings=statistics.mean(counts),
                             crossings_se=statistics.stdev(counts)/math.sqrt(len(counts)),
                             zero_crossings=counts.count(0))
                report(group)
                if (m,r,t)==(12,1,256):
                    primary[graph,method] = group
    d0,d1 = (primary["doorway",k] for k in METHODS)
    c0,c1 = (primary["complete",k] for k in METHODS)
    gain = abs(d0["expected_bias"]) - abs(d1["expected_bias"])
    crossing = d1["expected_crossings"]/d0["expected_crossings"]
    control = abs(abs(c1["expected_bias"])-abs(c0["expected_bias"]))
    tests = [gain>=0.20, crossing>=4, control<=0.03]
    verdict = dict(doorway_absolute_bias_reduction=gain, doorway_crossing_ratio=crossing,
                   control_absolute_bias_difference=control, tests=tests,
                   label=("supported within stated scope" if all(tests) else
                          "partially supported" if any(tests) else "refuted"))
    (out/"verdict.json").write_text(json.dumps(verdict,indent=2)+"\n")
    return verdict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action",required=True)
    run = sub.add_parser("experiment",help="generate all registered trials and summaries")
    run.add_argument("--out",type=Path,required=True)
    tr = sub.add_parser("trace",help="print a replayable trajectory to stdout as CSV")
    tr.add_argument("--graph",choices=GRAPHS,default="doorway")
    tr.add_argument("--m",type=int,choices=(6,12,24),default=12)
    tr.add_argument("--r",type=int,choices=(1,4),default=1)
    tr.add_argument("--method",choices=METHODS,default="mixed")
    tr.add_argument("--seed",type=int,default=0)
    tr.add_argument("--steps",type=int,default=256)
    args = parser.parse_args()
    if args.action == "experiment":
        print(json.dumps(experiment(args.out),indent=2))
    else:
        if args.steps < 1:
            parser.error("--steps must be positive")
        simulate(args.graph,args.m,args.r,args.method,args.seed,(args.steps,),Rows(sys.stdout))


if __name__ == "__main__":
    main()
