"""Replay the finite, paired filter-budget sensitivity protocol in docs/bloom-protocol.md."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from engine import POLICIES
from replay import FAMILIES, digest, generate, replay
from run_heat import atomic_text, positive

BUDGETS = (0, 4, 10)
SEEDS = range(100, 106)
FILTER_COUNTS = ("bloom_checks", "bloom_negatives", "bloom_false_positives",
                 "bloom_true_positives", "bloom_bytes_built")
CONTROL_FIELDS = ("hits", "misses", "final_sha256", "wa", "online_flush", "online_read",
                  "online_write", "drain_flush", "drain_read", "drain_write", "canonical_read",
                  "canonical_write", "pick_age", "obsolete", "tombstones_gc")


def trial(spec):
    family, seed = spec
    events = list(generate(family, seed, 20000))
    fingerprint = digest(events)
    rows = []
    for policy in POLICIES:
        for budget in BUDGETS:
            result = replay(events, policy, bloom_bits=budget)
            if budget == 0:
                baseline = result
            else:
                if any(baseline[k] != result[k] for k in CONTROL_FIELDS):
                    raise AssertionError(f"unpaired controls: {spec} {policy} {budget}")
                if (result["miss_p95"] > baseline["miss_p95"] or
                        result["miss_mean"] > baseline["miss_mean"]):
                    raise AssertionError("Bloom precheck increased data probes")
                if result["bloom_checks"] != sum(result[k] for k in FILTER_COUNTS[1:4]):
                    raise AssertionError("filter candidate counts do not balance")
            selected = ("events", *CONTROL_FIELDS, "miss_p95", "miss_mean")
            rows.append(dict(family=family, seed=seed, policy=policy, bits_per_key=budget,
                             trace_sha256=fingerprint, **{k: result[k] for k in selected},
                             **{k: result.get(k, 0) for k in FILTER_COUNTS}))
    if len({r["final_sha256"] for r in rows}) != 1:
        raise AssertionError("policies disagree about final visible state")
    return rows


def summarize(rows):
    cells = {(r["family"], r["seed"], r["policy"], r["bits_per_key"]): r for r in rows}
    lines = [
        "# 启用文件位图后的负查代价",
        "",
        "共 216 次回放。每族 6 条轨迹，每条 20,000 次合成操作。下表先在每个种子内求负查 p95，"
        "再对种子取均值。差值为同种子文件探测数之差，负值表示 heat 更少。",
        "",
        "| 负载 | 位/键 | roundrobin | overlap | cold | heat | heat − overlap | heat − cold | heat 优于 overlap 的种子 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for family in FAMILIES:
        for budget in BUDGETS:
            values = {p: [cells[family, s, p, budget]["miss_p95"] for s in SEEDS] for p in POLICIES}
            diffs = [[a-b for a, b in zip(values["heat"], values[p])] for p in ("overlap", "cold")]
            fields = [family, str(budget), *(f"{mean(values[p]):.2f}" for p in POLICIES),
                      *(f"{mean(delta):+.2f}" for delta in diffs),
                      f"{sum(delta < 0 for delta in diffs[0])}/6"]
            lines.append("| " + " | ".join(fields) + " |")
    lines.extend(["", "以下为按实际文件候选数汇总的比率，行合计跨三个族和四种策略。每次文件级假阳性都触发一次读取。"
                  "累计位图构建字节包含清尾，表示整个回放中所有分配之和。",
                  "", "| 位/键 | 文件候选 | 确定排除 | 真实命中 | 假阳性 | 缺键文件假阳性率 | 累计位图字节 |",
                  "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for budget in BUDGETS[1:]:
        counts = [sum(r[k] for r in rows if r["bits_per_key"] == budget) for k in FILTER_COUNTS]
        checks, negatives, fp, tp, built = counts
        lines.append(f"| {budget} | {checks} | {negatives} | {tp} | {fp} | {fp/(fp+negatives):.2%} | {built} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=positive, default=1)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        groups = pool.map(trial, ((f, s) for f in FAMILIES for s in SEEDS))
        rows = [r for group in groups for r in group]
    with atomic_text(args.out/"bloom.csv") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with atomic_text(args.out/"bloom.md") as out:
        out.write(summarize(rows))
    print(f"{len(rows)} checked paired replays, {len(FAMILIES)*len(SEEDS)} synthetic traces")


if __name__ == "__main__":
    main()
