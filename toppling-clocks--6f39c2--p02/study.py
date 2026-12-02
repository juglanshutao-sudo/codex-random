"""Matched disturbances. Neither tested injection is written back to the driven chain."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
from random import Random
import tempfile

from sandpile import classify, measure, neighbors, recurrent, rows, serial

CATEGORIES = ("both_zero", "edge_zero", "interior_zero", "both_tie", "size_tie",
              "duration_tie", "concordant", "discordant")
FIELDS = ("size", "duration", "lost", "area", "peak")
DEFAULT_SIZES = (7, 11, 15)
DEFAULT_SEEDS = (17, 31, 73, 109)


def summary(records):
    counts = Counter(row["order"] for row in records)
    comparable = counts["discordant"] + counts["concordant"]
    return dict(total=len(records), categories={k: counts[k] for k in CATEGORIES},
                comparable=comparable, conditional_rate=counts["discordant"]/comparable if comparable else None,
                unconditional_rate=counts["discordant"]/len(records) if records else None)


def paired_chain(n, seed, samples):
    graph = neighbors(n)
    edge = [i for i, adjacent in enumerate(graph) if len(adjacent) < 4]
    interior = [i for i, adjacent in enumerate(graph) if len(adjacent) == 4]
    drive, probe = Random(seed), Random(seed + 104729)
    board = [3] * (n*n)

    def advance(count):
        nonlocal board
        for _ in range(count):
            board = serial(board, drive.randrange(n*n), graph)[0]

    advance(8*n*n)
    records, witness = [], None
    for index in range(1, samples + 1):
        advance(n)
        if not recurrent(board, graph):
            raise ArithmeticError("snapshot outside recurrent class")
        sites = [probe.choice(edge), probe.choice(interior)]
        results = [measure(board, s, graph) for s in sites]
        order = classify(*results)
        coords = [list(divmod(s, n)) for s in sites]
        record = dict(side=n, seed=seed, index=index, after_additions=8*n*n+index*n,
                      board_sha256=hashlib.sha256(bytes(board)).hexdigest(), order=order)
        for role, coord, result in zip(("edge","interior"), coords, results):
            record[role] = dict(site=coord, **{f: result[f] for f in FIELDS})
        records.append(record)
        if order == "discordant" and witness is None:
            witness = dict(grid=rows(board, n), sites=coords, side=n, seed=seed, index=index)
    return records, witness


def validate(sizes, seeds, samples):
    if any(type(seed) is not int or seed < 0 for seed in seeds):
        raise ValueError("seeds must be nonnegative integers")
    if len(set(sizes)) != len(sizes) or len(set(seeds)) != len(seeds):
        raise ValueError("size and seed lists must each be unique")
    if not sizes or not seeds or any(type(n) is not int or not 3 <= n <= 31 for n in sizes):
        raise ValueError("at least one seed and one square size in 3..31 required")
    if type(samples) is not int or samples < 1 or samples > 2000 or len(seeds) > 32:
        raise ValueError("use 1..2000 pairs per seed and at most 32 seeds")
    work = len(seeds)*sum((8*n*n + samples*n)*n*n for n in sizes)
    if work > 100_000_000:
        raise ValueError("experiment exceeds the 100-million cell-update budget")


def study(sizes, seeds, samples):
    validate(sizes, seeds, samples)
    records, by_seed, by_size = [], [], []
    witness = None
    for n in sizes:
        group = []
        for seed in seeds:
            batch, example = paired_chain(n, seed, samples)
            witness = witness or example
            group.extend(batch)
            by_seed.append(dict(side=n, seed=seed, **summary(batch)))
        records.extend(group)
        by_size.append(dict(side=n, **summary(group)))
    passed = sum((row["conditional_rate"] or 0) >= 0.02 for row in by_size)
    registered = (set(sizes) == set(DEFAULT_SIZES) and set(seeds) == set(DEFAULT_SEEDS)
                  and samples == 96)
    return dict(protocol="open-square-single-grain-v1", sizes=list(sizes), seeds=list(seeds),
                pairs_per_seed=samples, by_size=by_size, by_seed=by_seed, overall=summary(records),
                registered_design=registered, registered_threshold_passed=passed >= 2 if registered else None,
                witness=witness, records=records)


def write_report(path, report):
    """Serialize completely before atomically replacing a result."""
    path = Path(path)
    payload = (json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    if path.suffix == ".gz":
        payload = gzip.compress(payload, mtime=0)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temporary = Path(f.name)
            f.write(payload)
        temporary.replace(path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description="测量边界与内部两次投沙的严重度逆序率。")
    p.add_argument("--sizes", nargs="+", type=int, default=DEFAULT_SIZES)
    p.add_argument("--seeds", nargs="+", type=int, default=DEFAULT_SEEDS)
    p.add_argument("--samples", type=int, default=96)
    p.add_argument("--out", type=Path, help="保存完整 JSON，文件名以 .gz 结尾时压缩")
    args = p.parse_args()
    try:
        report = study(args.sizes, args.seeds, args.samples)
        if args.out:
            write_report(args.out, report)
    except (ValueError, OSError) as exc:
        p.exit(2, f"实验参数或输出错误 — {exc}\n")
    print("side   pairs   comparable   reversals   conditional   all-pairs")
    for row in report["by_size"]:
        rate = row["conditional_rate"]
        display = "n/a" if rate is None else f"{rate:.2%}"
        print(f"{row['side']:4} {row['total']:7} {row['comparable']:12} "
              f"{row['categories']['discordant']:11} {display:>13} {row['unconditional_rate']:11.2%}")
    if report["registered_design"]:
        print("registered threshold passed =", report["registered_threshold_passed"])


if __name__ == "__main__":
    main()
