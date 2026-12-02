"""Counterfactual error audit of archived selective block reductions."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

from experiment import seeds
from reduction import (FAMILIES, ORDERS, SPANS, TINY_RULES, base_arrays,
                       block_stats, kbn, permutation, select)

METHODS = ("plain", "ratio", "mass", "uniform", "all")
OUTCOMES = ("both_hit", "merge_lost_hit", "merge_recovered_hit", "both_miss")


def audit_tree(values):
    """Round exact additions one node at a time and retain signed residuals."""
    level = list(map(Fraction, values))
    residuals = []
    while len(level) > 1:
        new = []
        error = Fraction()
        for first, second in zip(level[::2], level[1::2]):
            true = first + second
            rounded = Fraction(float(true))
            error += rounded - true
            new.append(rounded)
        if len(level) % 2:
            new.append(level[-1])
        level = new
        residuals.append(error)
    return level[0], residuals


def decompose(blocks, true, ref):
    block_total = sum(map(Fraction, blocks), Fraction())
    actual, levels = audit_tree(blocks)
    local = block_total - true
    merge = actual - block_total
    if sum(levels) != merge or actual - true != local + merge:
        raise ArithmeticError("精确误差未闭合")
    ideal_merge = float(block_total)
    actual_hit, ideal_hit = (float(actual) == ref, ideal_merge == ref)
    outcome = {(True, True): "both_hit", (False, True): "merge_lost_hit",
               (True, False): "merge_recovered_hit", (False, False): "both_miss"}
    return float(actual), ideal_merge, local, merge, levels, outcome[actual_hit, ideal_hit]


def dyadic(value):
    if not value:
        return "0"
    n, d = value.as_integer_ratio()
    trailing = (abs(n) & -abs(n)).bit_length()-1
    return f"{n >> trailing:x}p{trailing-d.bit_length()+1}"


def entries(path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        rows = {}
        for row in csv.DictReader(f):
            key = (int(row["span"]), int(row["seed"]), row["family"], row["order"])
            if key in rows:
                raise ValueError(f"重复案例 {key}")
            rows[key] = row
    count, rem = divmod(len(rows), len(SPANS)*len(FAMILIES)*len(ORDERS))
    expected = {(s, z, f, o) for s in SPANS for z in range(count)
                for f in FAMILIES for o in ORDERS}
    if rem or not count or rows.keys() != expected:
        raise ValueError("逐例表未覆盖完整试验设计")
    return count, rows


def diagnostics(source, rule, output):
    path = source / "observations.csv.gz"
    count, rows = entries(path)
    counts = {p: Counter(dict.fromkeys(OUTCOMES, 0)) for p in METHODS}
    examples = {}
    interventions = Counter()
    with (output / "cases.csv.gz").open("wb") as target:
        with gzip.GzipFile(filename="", mode="wb", fileobj=target, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["span", "seed", "family", "order", "policy", "actual",
                                 "exact_merge", "reference", "ideal_blocks_tree",
                                 "ideal_blocks_exact_merge", "outcome", "local_error",
                                 "merge_error", *[f"level_{i}_error" for i in range(1, 6)]])
                for span in SPANS:
                    for seed in range(count):
                        arrays = base_arrays(span, seed, rule)
                        rationals = {v: Fraction(v) for v in set(arrays["concentrated"])}
                        for fam in ("concentrated", "dispersed"):
                            for order in ORDERS:
                                key = (span, seed, fam, order)
                                pseed, useed = seeds(span, seed, order)
                                values = permutation(arrays[fam], order, pseed)
                                blocks = [values[i:i+128] for i in range(0, len(values), 128)]
                                analyze_case(blocks, rationals, rows[key], key, useed, writer,
                                             counts, interventions, examples)
    result = {"tiny_rule": rule, "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "primary_cases": count*len(SPANS)*2*len(ORDERS), "policies": counts,
              "ideal_blocks": interventions, "examples": examples}
    (output / "summary.json").write_text(json.dumps(result, indent=2)+"\n")


def analyze_case(blocks, rationals, row, key, useed, writer, counts, interventions, examples):
    exact_blocks = [sum((rationals[v] for v in b), Fraction()) for b in blocks]
    true = sum(exact_blocks, Fraction())
    ref = float(true)
    if ref != float.fromhex(row["reference"]):
        raise ValueError(f"输入生成规则与归档真值不符 {key}")
    optimal = [float(v) for v in exact_blocks]
    best_tree = float(audit_tree(optimal)[0])
    best_merge = float(sum(map(Fraction, optimal), Fraction()))
    interventions["ideal_blocks_tree_hits"] += best_tree == ref
    interventions["ideal_blocks_exact_merge_hits"] += best_merge == ref
    normal, masses = block_stats(blocks)
    corrected = [kbn(b) for b in blocks]
    for method in METHODS:
        if method == "all":
            blocks_out = corrected
        elif method == "plain":
            blocks_out = normal
        else:
            idx = select(normal, masses, method, 4, useed)
            if list(map(int, row[method+"_blocks"].split())) != idx:
                raise ValueError(f"归档的选块不符 {key} {method}")
            blocks_out = normal.copy()
            for i in idx:
                blocks_out[i] = corrected[i]
        actual, merged, local, merge, levels, outcome = decompose(blocks_out, true, ref)
        if actual.hex() != row[method+"_hex"]:
            raise ValueError(f"分数树与归档的最终结果不符 {key} {method}")
        stats = counts[method]
        stats[outcome] += 1
        stats["actual_hits"] += actual == ref
        stats["exact_merge_hits"] += merged == ref
        stats["fraction_identity_checks"] += 1
        if actual != ref:
            if abs(local) > abs(merge):
                larger = "larger_local"
            elif abs(local) < abs(merge):
                larger = "larger_merge"
            else:
                larger = "equal"
            stats[larger+"_among_misses"] += 1
            stats["opposite_sign_among_misses"] += local * merge < 0
            for i, err in enumerate(levels, 1):
                stats[f"nonzero_level_{i}_among_misses"] += bool(err)
        if method == "ratio" and outcome not in examples:
            examples[outcome] = {"key": key, "policy": method, "actual": actual.hex(),
                                 "exact_merge": merged.hex(), "reference": ref.hex(),
                                 "local": dyadic(local), "merge": dyadic(merge)}
        writer.writerow([*key, method, actual.hex(), merged.hex(), ref.hex(),
                         best_tree.hex(), best_merge.hex(), outcome,
                         dyadic(local), dyadic(merge), *map(dyadic, levels)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--tiny-rule", choices=TINY_RULES, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.out.exists():
            raise ValueError("请使用新输出目录")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent, prefix=".sum-audit-") as temp:
            output = Path(temp) / "result"
            output.mkdir()
            diagnostics(args.source, args.tiny_rule, output)
            if args.out.exists():
                raise ValueError("输出目录已被其他运行占用")
            os.rename(output, args.out)
        print(args.out / "summary.json")
    except (ValueError, OSError, ArithmeticError, KeyError) as exc:
        parser.exit(2, f"审计错误：{exc}\n")


if __name__ == "__main__":
    main()
