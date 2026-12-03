"""固定期望查询预算的预试和确认实验。运行时直接计数 visited.__contains__。"""
import argparse
import csv
from functools import partial
import gzip
import io
import json
from pathlib import Path
import statistics
from typing import NamedTuple

from exact import reference
from experiment import blind, growth, stream

SEED = 64012026
PILOT = 4096
BUDGET = 40000
REPEATS = 24
LENGTHS = (3, 14, 24)
SAMPLERS = {"blind": blind, "growth": growth, "skip_back": partial(growth, skip_back=True)}
LABELS = {"blind": "盲采", "growth": "四邻居生长", "skip_back": "跳过来路生长"}


class CountedSet(set):
    def __init__(self, initial):
        super().__init__(initial)
        self.checks = 0

    def __contains__(self, member):
        self.checks += 1
        return super().__contains__(member)


class Moments(NamedTuple):
    attempts: int
    total: int
    squares: int
    queries: int


def traced(sampler, n, rng):
    visited = None

    def create(initial):
        nonlocal visited
        visited = CountedSet(initial)
        return visited

    attempt = sampler(n, rng, visited_factory=create)
    return attempt, visited.checks


def collect(stage, n, method, block, count, writer, group_writer):
    rng = stream(SEED, "cost", stage, n, method, block)
    sampler = SAMPLERS[method]
    total = squares = queries = 0
    for trial in range(count):
        result, actual = traced(sampler, n, rng)
        writer.writerow((stage, n, method, block, trial, *result, actual))
        total += result.weight
        squares += result.weight**2
        queries += actual
    group = Moments(count, total, squares, queries)
    group_writer.writerow((stage, n, method, block, *group))
    return group


def describe(blocks, exact):
    count, total, squares, queries = map(sum, zip(*blocks))
    variance = (count*squares-total**2)/(count*(count-1))
    mean_queries = queries/count
    means = [b.total/(b.attempts*exact) for b in blocks]
    return dict(mean_queries=mean_queries, mean_block_cost=queries/len(blocks),
                budget_error=queries/(len(blocks)*BUDGET)-1, signed_error=statistics.mean(means)-1,
                relative_variance=variance/exact**2, coefficient=variance/exact**2*mean_queries,
                block_relative_variance=statistics.variance(means))


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    raw_file = folder/"cost-attempts.csv.gz"
    records = []
    with raw_file.open("wb") as binary, \
         gzip.GzipFile(filename="", mode="wb", fileobj=binary, mtime=0, compresslevel=6) as compressed, \
         io.TextIOWrapper(compressed, encoding="utf-8", newline="") as raw, \
         (folder/"cost-blocks.csv").open("w", newline="") as groups:
        writer = csv.writer(raw)
        group_writer = csv.writer(groups)
        writer.writerow(("stage", "n", "method", "block", "trial", "weight", "accepted_steps", "outcome", "queries"))
        group_writer.writerow(("stage", "n", "method", "block", *Moments._fields))
        known = reference()
        for n in LENGTHS:
            for method in SAMPLERS:
                pilot = collect("pilot", n, method, 0, PILOT, writer, group_writer)
                count = BUDGET*PILOT//pilot.queries
                blocks = [collect("confirm", n, method, i, count, writer, group_writer) for i in range(REPEATS)]
                metrics = describe(blocks, known[n])
                records.append(dict(n=n, method=method, pilot_mean=pilot.queries/PILOT,
                                    fixed_attempts=count, **metrics))
    for row in records:
        base = next(r for r in records if r["n"] == row["n"] and r["method"] == "blind")
        k = base["coefficient"]
        row["cost_change"] = row["coefficient"]/k-1 if k else None
        row["budget_matches"] = abs(row["budget_error"]) <= .05
    summary = dict(seed=SEED, pilot=PILOT, query_target=BUDGET, confirmation_blocks=REPEATS,
                   results=records)
    (folder/"cost-results.json").write_text(json.dumps(summary, indent=2)+"\n")
    print("# 各区组预期 40,000 次集合查询\n")
    print("|步数|算法|预试每次查询|固定尝试数/组|实际查询/组|预算偏差|K|K 相对盲采|区组均值相对方差|计数相对误差|")
    print("|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in records:
        change = "无定义" if r["cost_change"] is None else f'{r["cost_change"]:+.2%}'
        print(f'|{r["n"]}|{LABELS[r["method"]]}|{r["pilot_mean"]:.3f}|{r["fixed_attempts"]:,}|'
              f'{r["mean_block_cost"]:,.1f}|{r["budget_error"]:+.3%}|{r["coefficient"]:.4f}|'
              f'{change}|{r["block_relative_variance"]:.6f}|{r["signed_error"]:+.2%}|')
    print("\nK 是单次相对方差乘平均查询数。K/Q 是大预算下均值相对方差的近似值。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path)
    action.add_argument("--replay", action="store_true", help="print measured queries on boundary paths")
    args = parser.parse_args()
    if args.replay:
        from replay import TraceChoices
        cases = [(m, n, "ENNWWSE") for m in ("growth", "skip_back") for n in (7, 8)]
        cases += [("blind", 4, "ENWS")] + [(m, 0, "") for m in SAMPLERS]
        for method, n, path in cases:
            attempt, lookups = traced(SAMPLERS[method], n, TraceChoices(path))
            print(json.dumps(dict(method=method, n=n, directions=path, **attempt._asdict(), queries=lookups)))
    else:
        run(args.out)
