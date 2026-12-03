"""Run paired experiments and preserve compact, deterministic outcomes."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median

from counters import assess, scores, summarize
from orders import ORDERS, arrange, permutations

EXAMPLES = Path(__file__).resolve().parent / "examples"


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(events):
    return hashlib.sha256(json.dumps(events, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def evaluate(events, slots, threshold):
    exact, sketches = summarize(events, slots)
    results = {}
    for s in sketches:
        result = assess(exact, s, threshold)
        result["occupancy"] = len(s.values)
        if s.name == "SpaceSaving":
            assert sum(c for c, _ in s.values.values()) == sum(exact.values())
            result["evictions"] = s.evictions
        else:
            assert sum(s.values.values()) + (slots + 1) * s.decrements == sum(exact.values())
            result["cancellations"] = s.decrements
        results[s.name] = result
    return exact, results


def run_study(out):
    shoulder, tiny = (read(EXAMPLES / name) for name in ("shoulder.json", "tiny.json"))
    n, threshold = sum(shoulder.values()), 160
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for order in ORDERS:
        seeds = range(40) if order.endswith("shuffle") else [0]
        for seed in seeds:
            events = list(arrange(shoulder, order, seed))
            stream_sha = digest(events)
            for slots in (4, 8, 16, 32):
                exact, results = evaluate(events, slots, threshold)
                assert exact == shoulder
                for algorithm, result in results.items():
                    for policy, report in result["reports"].items():
                        rows.append(dict(order=order, seed=seed, slots=slots, algorithm=algorithm,
                                         policy=policy, **scores(report),
                                         midpoint_mae=result["midpoint_mae"],
                                         max_midpoint_error=result["max_midpoint_error"],
                                         absent_ceiling=result["absent_ceiling"],
                                         stream_sha256=stream_sha))
    with (out / "paired.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    distributions = Counter()
    witnesses = {}
    total = 0
    for events in permutations(tiny):
        exact, results = evaluate(events, 2, 2)
        assert exact == tiny
        total += 1
        for algorithm, result in results.items():
            for policy, report in result["reports"].items():
                signature = (algorithm, policy, tuple(report["tp"]), tuple(report["fp"]), tuple(report["fn"]))
                distributions[signature] += 1
                witnesses.setdefault(signature, events)
    assert total == 12600
    dump(out / "exhaustive.json", dict(bag=tiny, slots=2, threshold=2, distinct_orders=total,
         outcomes=[dict(algorithm=key[0], policy=key[1], tp=key[2], fp=key[3], fn=key[4],
                        count=distributions[key],
                        replay=dict(events=witnesses[key], slots=2, threshold=2))
                   for key in sorted(distributions)]))

    focus = [r for r in rows if r["slots"] == 8 and r["algorithm"] == "SpaceSaving"
             and r["policy"] == "possible"]
    paired = {r["order"]: r["fp"] for r in focus if r["order"] in ("hot-first", "hot-last")}
    shuffled = [r["fp"] for r in focus if r["order"] == "unit-shuffle"]
    guarantee = [r for r in rows if n <= r["slots"] * threshold and r["policy"] == "possible"]
    summary = dict(n=n, distinct=len(shoulder),
                   true_heavy=sorted(k for k, count in shoulder.items() if count > threshold),
                   strict_threshold=threshold, large_orders=len({r["stream_sha256"] for r in rows}),
                   paired_rows=len(rows), exhaustive_orders=total, observed=paired,
                   H1=dict(fp_gap=abs(paired["hot-first"] - paired["hot-last"]),
                           supported=abs(paired["hot-first"] - paired["hot-last"]) >= 2),
                   H2=dict(shuffled_fp_median=median(shuffled), max_block_fp=max(paired.values()),
                           supported=median(shuffled) < max(paired.values())),
                   H3=dict(cases=len(guarantee), missed_total=sum(r["fn"] for r in guarantee),
                           supported=all(r["fn"] == 0 for r in guarantee)))
    dump(out / "results.json", summary)
    return summary
