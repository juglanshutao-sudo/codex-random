"""Reproduce, replay and audit the four-corner label-placement experiment."""
import argparse
import csv
from hashlib import sha256
import json
import io
from pathlib import Path
import platform
from statistics import median, quantiles
from time import perf_counter_ns

from atlas import Map, SOLVERS, graph
from corpus import corpus, map_case
from verify import direct_optimum, validate


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"


def write(path, obj):
    path.write_text(dump(obj), encoding="utf-8")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def timed(fn):
    before = perf_counter_ns()
    result = fn()
    return result, perf_counter_ns() - before


def solve_order(case, repeats):
    g = graph(case)
    build_times = [timed(lambda: graph(case))[1] for _ in range(repeats)]
    timings = {name: [] for name in SOLVERS}
    results = {name: fn(g) for name, fn in SOLVERS.items()}
    names = list(SOLVERS)
    for rep in range(repeats):
        for name in names[rep % len(names):] + names[:rep % len(names)]:
            _, ns = timed(lambda: SOLVERS[name](g))
            timings[name].append(ns)
    records = {}
    for name, result in results.items():
        pairs = [(g.candidates[v].i, g.candidates[v].corner) for v in result.picks]
        validate(case, pairs)
        records[name] = {"count": len(pairs), "picks": pairs, "work": result.work,
                         "ns": timings[name]}
    return {"candidates": len(g.candidates), "edges": sum(m.bit_count() for m in g.edges)//2,
            "build_ns": build_times, "methods": records}


def family_of(name):
    return name.rsplit("-", 1)[0] if name.rsplit("-", 1)[-1].isdigit() else "witness"


def aggregate(rows):
    counts = {m: [r["methods"][m]["count"] for r in rows] for m in SOLVERS}
    total = {m: sum(v) for m, v in counts.items()}
    deficit = total["exact"] - total["first_fit"]
    gain = total["swap"] - total["first_fit"]
    gaps = sorted(o-l for o, l in zip(counts["exact"], counts["swap"]))
    worst = max(gaps)
    quartiles = quantiles(gaps, n=4, method="inclusive") if len(gaps)>1 else gaps*3
    paired = list(zip(counts["swap"], counts["low_degree"]))
    return {"maps": len(rows), "total": total, "deficit": deficit, "recovered": gain,
            "recovery": gain/deficit if deficit else None,
            "improved": sum(l > g for l, g in zip(counts["swap"], counts["first_fit"])),
            "remaining_gap_quartiles": quartiles,
            "swap_vs_low_degree": {"wins": sum(l>d for l,d in paired),
                                   "ties": sum(l==d for l,d in paired),
                                   "losses": sum(l<d for l,d in paired)},
            "reached_optimum": gaps.count(0), "median_remaining_gap": median(gaps),
            "worst_remaining_gap": worst,
            "worst_examples": [r["name"] for r in rows
                               if r["methods"]["exact"]["count"]-r["methods"]["swap"]["count"] == worst],
            "median_solve_ns": {m: median(median(r["methods"][m]["ns"]) for r in rows) for m in SOLVERS},
            "median_swap_to_first_time_ratio": median(median(r["methods"]["swap"]["ns"]) /
                  median(r["methods"]["first_fit"]["ns"]) for r in rows),
            "median_build_ns": median(median(r["build_ns"]) for r in rows)}


def summarize(rows):
    cohorts = {}
    ordinary = [r for r in rows if r["order"] == "forward"]
    for family in sorted(set(r["family"] for r in ordinary)):
        cohorts[family] = aggregate([r for r in ordinary if r["family"] == family])
    primary = [r for r in ordinary if r["family"] in ("corridor", "cluster")]
    if primary:
        cohorts["crowded"] = aggregate(primary)
        cohorts["crowded_reversed"] = aggregate([r for r in rows if r["order"] == "reverse"
                                                 and r["family"] in ("corridor", "cluster")])
    reverse = {(r["name"], r["order"]): r for r in rows}
    order_changed = {m: sum(r["methods"][m]["count"] !=
                     reverse[r["name"], "reverse"]["methods"][m]["count"]
                     for r in ordinary if r["family"] != "witness") for m in SOLVERS}
    return {"cohorts": cohorts, "reversal_changed_seeded_counts": order_changed}


def csv_report(rows):
    f = io.StringIO(newline='')
    writer = csv.writer(f)
    writer.writerow(["case", "family", "order", "solver", "coverage", "candidates", "edges",
                     "median_solve_ns", "median_graph_ns", "work"])
    for r in rows:
        for method in SOLVERS:
            val = r["methods"][method]
            writer.writerow([r["name"], r["family"], r["order"], method, val["count"],
                             r["candidates"], r["edges"], median(val["ns"]),
                             median(r["build_ns"]), json.dumps(val["work"], sort_keys=True)])
    return f.getvalue().encode('utf-8')


def benchmark(out, cases, repeats):
    out.mkdir(parents=True, exist_ok=True)
    write(out/"maps.json", [case.record() for case in cases])
    rows = []
    for case in cases:
        for order, workcase in (("forward", case), ("reverse", case.reversed())):
            row = solve_order(workcase, repeats)
            rows.append({"name": case.name, "order": order, "family": family_of(case.name), **row})
    meta = {"python": platform.python_version(), "platform": platform.platform(),
            "cpu": platform.machine(), "timer": "perf_counter_ns", "warm_repeats": repeats,
            "corpus_sha256": sha256((out/"maps.json").read_bytes()).hexdigest()}
    write(out/"runs.json", {"environment": meta, "rows": rows})
    write(out/"summary.json", summarize(rows))
    (out/"scores.csv").write_bytes(csv_report(rows))
    return summarize(rows)


def check(out):
    maps = [Map.load(c) for c in read(out/"maps.json")]
    raw = read(out/"runs.json")
    assert sha256((out/"maps.json").read_bytes()).hexdigest() == raw["environment"]["corpus_sha256"]
    cases = {m.name: m for m in maps}
    assert len(cases) == len(maps)
    assert sorted((r["name"],r["order"]) for r in raw["rows"]) == sorted(
        (m.name,o) for m in maps for o in ("forward", "reverse"))
    for r in raw["rows"]:
        case = cases[r["name"]]
        case = case if r["order"] == "forward" else case.reversed()
        g = graph(case)
        assert r["family"] == family_of(r["name"])
        assert (r["candidates"], r["edges"]) == (len(g.candidates), sum(m.bit_count() for m in g.edges)//2)
        assert set(r["methods"]) == set(SOLVERS)
        for name, method in SOLVERS.items():
            record = r["methods"][name]
            validate(case, record["picks"])
            result = method(g)
            picks = [[g.candidates[v].i, g.candidates[v].corner] for v in result.picks]
            assert record["count"] == len(picks) and record["picks"] == picks, (case.name, name)
            assert record["work"] == result.work, (case.name, name)
            assert len(record["ns"]) == raw["environment"]["warm_repeats"] and min(record["ns"]) > 0
    assert (out/"scores.csv").read_bytes() == csv_report(raw["rows"]), "scores.csv differs from runs.json"
    assert summarize(raw["rows"]) == read(out/"summary.json")
    small = [map_case(f, s, n=6) for f in ("sparse", "corridor", "cluster") for s in range(12)]
    for case in small:
        assert direct_optimum(case) == len(SOLVERS["exact"](graph(case)).picks)
    print(f"Verified {len(maps)} maps, {len(raw['rows'])*len(SOLVERS)} solver runs, "
          f"all stored selections and {len(small)} independent tiny optima.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "check", "render"))
    parser.add_argument("--out", type=Path, default=Path(__file__).parent/"evidence")
    parser.add_argument("--input", type=Path, help="Ordered input maps JSON (default: frozen corpus)")
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.action == "run":
        if args.repeats < 1:
            parser.error("--repeats must be positive")
        cases = [Map.load(c) for c in read(args.input)] if args.input else corpus()
        if not cases or len({m.name for m in cases}) != len(cases):
            parser.error("Supply at least one map, with a unique name per map")
        summary = benchmark(args.out, cases, args.repeats)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif args.action == "check":
        check(args.out)
    else:
        from render import render
        render(args.out)


if __name__ == "__main__":
    main()
