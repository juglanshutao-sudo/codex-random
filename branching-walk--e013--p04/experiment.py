"""Square-lattice path counting experiment. Requires only Python's standard library."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import random
from typing import NamedTuple

from exact import reference


DIRECTIONS = (1, 1j, -1, -1j)
FORWARD = {d: tuple(f for f in DIRECTIONS if f != -d) for d in DIRECTIONS}
METHODS = ("blind", "growth")
DESIGN = (0, 3, 4, 8, 14, 24)
PRIMARY = (14, 24)
BOOTSTRAPS = 5000


class Attempt(NamedTuple):
    weight: int
    accepted_steps: int
    outcome: str


def blind(n, rng, visited_factory=set):
    position = 0
    visited = visited_factory((position,))
    choices = DIRECTIONS
    for step in range(n):
        direction = rng.choice(choices)
        position += direction
        if position in visited:
            return Attempt(0, step, "collision")
        visited.add(position)
        choices = FORWARD[direction]
    return Attempt(4 * 3 ** (n-1) if n else 1, n, "success")


def growth(n, rng, visited_factory=set, skip_back=False):
    position = 0
    visited = visited_factory((position,))
    directions = DIRECTIONS
    weight = 1
    for step in range(n):
        choices = [d for d in directions if position+d not in visited]
        if not choices:
            return Attempt(0, step, "trap")
        weight *= len(choices)
        direction = rng.choice(choices)
        position += direction
        visited.add(position)
        if skip_back:
            directions = FORWARD[direction]
    return Attempt(weight, n, "success")


def stream(seed, *labels):
    raw = "|".join(map(str, (seed, *labels))).encode("ascii")
    return random.Random(int.from_bytes(hashlib.sha256(raw).digest(), "big"))


class Block(NamedTuple):
    count: int
    total: int
    squares: int
    failed: int


def combine(blocks):
    return Block(*map(sum, zip(*blocks)))


def variance(block):
    count, total, squares, _ = block
    return (count*squares - total*total) / (count * (count-1))


def describe(blocks, truth):
    block = combine(blocks)
    mean = block.total / block.count
    return dict(attempts=block.count, estimate=mean, rel_error=mean/truth-1,
                rel_variance=variance(block)/truth**2, failures=block.failed,
                failure_rate=block.failed/block.count)


def reduction(blind_blocks, growth_blocks):
    v_blind = variance(combine(blind_blocks))
    if v_blind == 0:
        return None
    return 1 - variance(combine(growth_blocks))/v_blind


def lower_bound(blind_blocks, growth_blocks, rng):
    draws = []
    for _ in range(BOOTSTRAPS):
        a = rng.choices(blind_blocks, k=len(blind_blocks))
        b = rng.choices(growth_blocks, k=len(growth_blocks))
        value = reduction(a, b)
        if value is None:
            return None
        draws.append(value)
    return sorted(draws)[math.ceil(BOOTSTRAPS * 0.025)-1]


def sample_block(sampler, n, rng, budget, writer, method, block):
    total = squares = failed = 0
    for trial in range(budget):
        attempt = sampler(n, rng)
        writer.writerow((n, method, block, trial, *attempt))
        total += attempt.weight
        squares += attempt.weight**2
        failed += attempt.outcome != "success"
    return Block(budget, total, squares, failed)


def report(results):
    parameters = results["parameters"]
    print("# 等尝试数下的方格自避游走计数\n")
    print(f'根种子 {parameters["seed"]}，每个算法在每个长度采样 '
          f'{parameters["blocks"]} 组 × {parameters["attempts_per_block"]} 次。\n')
    print("| 步数 | 方法 | 精确数 | 估计数 | 相对误差 | 单次相对方差 | 碰撞或陷死 |")
    print("|---:|:---|---:|---:|---:|---:|---:|")
    for row in results["results"]:
        for key, label in zip(METHODS, ("盲采", "生长")):
            m = row[key]
            print(f'| {row["n"]} | {label} | {row["exact"]:,} | {m["estimate"]:,.2f} | '
                  f'{m["rel_error"]:+.2%} | {m["rel_variance"]:.5f} | '
                  f'{m["failures"]:,} / {m["attempts"]:,} ({m["failure_rate"]:.2%}) |')
    print("\n盲采失败为首次自交，生长失败为走满前无出口。失败权重均为零。\n")
    print("| 步数 | 相对方差降幅 | 单侧下界 |")
    print("|---:|---:|---:|")
    for row in results["results"]:
        value = row["reduction"]
        bound = row["lower"]
        print(f'| {row["n"]} | {format(value, ".2%") if value is not None else "无定义"} | '
              f'{format(bound, ".2%") if bound is not None else "—"} |')
    print(f'\n预登记检验状态：{results["decision"]}。短链对照无推断下界。')


def run(opts):
    truths = reference()
    lengths = tuple(opts.lengths)
    if len(set(lengths)) != len(lengths) or any(n not in truths for n in lengths):
        raise ValueError("链长必须互不重复，且在 0..27 之间（附带参考表范围）。")
    if opts.blocks < 2 or opts.attempts_per_block < 1:
        raise ValueError("至少两个区组，每组至少一次尝试。")
    directory = opts.out
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    with (directory/"attempts.csv.gz").open("wb") as binary, \
         gzip.GzipFile(filename="", mode="wb", fileobj=binary, mtime=0) as zipped, \
         io.TextIOWrapper(zipped, encoding="utf-8", newline="") as raw, \
         (directory/"blocks.csv").open("w", newline="") as grouped:
        writer, block_writer = csv.writer(raw), csv.writer(grouped)
        writer.writerow(("n", "method", "block", "trial", "weight", "accepted_steps", "outcome"))
        block_writer.writerow(("n", "method", "block", *Block._fields))
        for n in lengths:
            row = dict(n=n, exact=truths[n])
            groups = {}
            for method, sampler in zip(METHODS, (blind, growth)):
                groups[method] = []
                for block in range(opts.blocks):
                    rng = stream(opts.seed, "sample", n, method, block)
                    moments = sample_block(sampler, n, rng, opts.attempts_per_block, writer, method, block)
                    groups[method].append(moments)
                    block_writer.writerow((n, method, block, *moments))
                row[method] = describe(groups[method], truths[n])
            row["reduction"] = reduction(*[groups[m] for m in METHODS])
            row["lower"] = lower_bound(groups["blind"], groups["growth"],
                                       stream(opts.seed, "bootstrap", n)) if n in PRIMARY else None
            rows.append(row)

    confirmed = [r for r in rows if r["n"] in PRIMARY]
    prescribed = (set(lengths) == set(DESIGN) and opts.blocks == 24 and
                  opts.attempts_per_block == 1024 and opts.seed == 20261202)
    decision = "探索参数，不执行预登记判定"
    if prescribed:
        passed = all(r["lower"] is not None and r["lower"] >= 0.5 for r in confirmed)
        decision = "通过，两处下界均达到 50%" if passed else "未通过"
    results = dict(parameters=dict(seed=opts.seed, lengths=lengths, blocks=opts.blocks,
                                  attempts_per_block=opts.attempts_per_block,
                                  bootstrap_resamples=BOOTSTRAPS),
                   results=rows, decision=decision)
    (directory/"results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False)+"\n")
    report(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lengths", type=int, nargs="+", default=DESIGN)
    parser.add_argument("--blocks", type=int, default=24)
    parser.add_argument("--attempts-per-block", type=int, default=1024)
    parser.add_argument("--seed", type=int, default=20261202)
    parser.add_argument("--out", type=Path, required=True)
    opts = parser.parse_args()
    try:
        run(opts)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
