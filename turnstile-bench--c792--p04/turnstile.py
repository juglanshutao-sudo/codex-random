"""Reproduce or replay the registered Turnstile Bench study."""
import argparse
import csv
import json
import math
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import fmean

from model import Walk, fixtures, harmonic

CHIPS = (1, 8, 31, 64, 127, 509)
MOVES = (16, 128, 1024)
RAW_FIELDS = "graph method key unit budget chips right steps at".split()
METH = ["rotor-zero", "rotor-phase", "rotor-offset", "random"]


def conditions(g):
    yield "rotor-zero", 0
    if g.name in {"clustered", "alternating"}:
        for key in range(64):
            yield "rotor-offset", key
    else:
        for key in range(32):
            yield "rotor-phase", key
    for key in range(256):
        yield "random", key


def checkpoints(g, method, key):
    walk = Walk(g, method, key)
    chip_targets, move_targets = set(CHIPS), set(MOVES)
    while chip_targets or move_targets:
        walk.step()
        for unit, value, targets in (("moves", walk.steps, move_targets), ("chips", walk.chips, chip_targets)):
            if value in targets:
                targets.remove(value)
                yield dict(zip(RAW_FIELDS, (g.name, method, key, unit, value, walk.chips, walk.right,
                                            walk.steps, walk.at)))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(groups, probabilities):
    result = []
    for (name, method, unit, budget), rows in sorted(groups.items()):
        p = float(probabilities[name])
        errors = [r["right"] / r["chips"] - p for r in rows if r["chips"]]
        result.append(dict(
            graph=name, method=method, unit=unit, budget=budget, runs=len(rows),
            undefined=len(rows) - len(errors), mean_chips=fmean(r["chips"] for r in rows),
            mean_steps=fmean(r["steps"] for r in rows),
            mae=fmean(map(abs, errors)) if errors else None,
            rmse=math.sqrt(fmean(e * e for e in errors)) if errors else None,
            bias=fmean(errors) if errors else None,
            iid_rmse=math.sqrt(p * (1 - p) / budget) if unit == "chips" else None))
    return result


def findings(summary):
    records = {(r["graph"], r["method"], r["unit"], r["budget"]): r for r in summary}
    def row(name, method, budget, unit="chips"):
        return records[name, method, unit, budget]

    lines = ["H1  fixed completed chips | 32 independent rotor configurations",
             "graph       chips   rotor RMSE   iid exact   MC RMSE"]
    favorable = []
    for name in ("path", "ladder", "grid"):
        for n in (127, 509):
            a = row(name, "rotor-phase", n)
            b = row(name, "random", n)
            favorable.append(a["rmse"] < a["iid_rmse"])
            lines.append(f'{name:11s} {n:5d} {a["rmse"]:12.6f} {a["iid_rmse"]:11.6f} {b["rmse"]:9.6f}')
    lines.append(f"H1 supported cells: {sum(favorable)}/{len(favorable)}")
    lines += ["", "H2  one transition kernel | 64 starting offsets",
              "chips    grouped RMSE    alternating RMSE    iid exact"]
    for n in (8, 64):
        a = row("clustered", "rotor-offset", n)
        b = row("alternating", "rotor-offset", n)
        lines.append(f'{n:5d} {a["rmse"]:15.6f} {b["rmse"]:19.6f} {a["iid_rmse"]:12.6f}')
    a = row("clustered", "rotor-offset", 8)
    b = row("clustered", "rotor-offset", 64)
    lines.append(f'H2 conditions met: {a["rmse"] > a["iid_rmse"] and b["rmse"] == 0}')
    z = row("gate", "rotor-zero", 16, "moves")
    r = row("gate", "random", 16, "moves")
    lines += ["", "H3  gate | 16 edge moves", f'zero-phase: {z["undefined"]}/1 undefined',
              f'random walks: {r["undefined"]}/{r["runs"]} undefined; '
              f'conditional RMSE {r["rmse"]:.6f}; mean completions {r["mean_chips"]:.6f}',
              f'H3 conditions met: {z["undefined"] == 1 and r["undefined"] >= r["runs"] / 4}']
    return "\n".join(lines) + "\n"


def run_bench(path):
    if path.exists():
        raise ValueError("output path exists; choose a new directory")
    path.parent.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    graphs = {}
    probabilities = {}
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        dest = Path(tmp) / "dataset"
        dest.mkdir()
        with (dest / "runs.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, RAW_FIELDS, lineterminator="\n")
            writer.writeheader()
            for name, graph in fixtures().items():
                h = harmonic(graph)
                probabilities[name] = h[graph.source]
                graphs[name] = dict(source=graph.source, edges=graph.edges,
                                    harmonic={k: str(v) for k, v in h.items()})
                for method, key in conditions(graph):
                    for row in checkpoints(graph, method, key):
                        writer.writerow(row)
                        groups[name, method, row["unit"], row["budget"]].append(row)
        (dest / "graphs.json").write_text(json.dumps(graphs, indent=2) + "\n", encoding="utf-8")
        summary = summarize(groups, probabilities)
        write_csv(dest / "summary.csv", summary)
        report = findings(summary)
        (dest / "findings.txt").write_text(report, encoding="utf-8")
        dest.rename(path)
    print(report, end="")


def trace(args):
    graph = fixtures()[args.graph]
    walk = Walk(graph, args.method, args.key)
    print(f"graph={graph.name} source={graph.source} P(R)={harmonic(graph)[graph.source]} "
          f"method={args.method} key={args.key}")
    print("move   from   edge   to   next_cursor   completed    R")
    for _ in range(args.moves):
        previous = walk.at
        dest = walk.step()
        next_cursor = "—" if args.method == "random" else str(walk.cursor[previous])
        print(f"{walk.steps:4d} {previous:>6} {walk.last_edge:6} {dest:>4} "
              f"{next_cursor:>13} {walk.chips:11d} {walk.right:4d}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    bench = commands.add_parser("bench", help="rebuild all integer observations and summaries")
    bench.add_argument("output", type=Path, help="a new directory")
    replay = commands.add_parser("trace", help="show every edge move in one run")
    replay.add_argument("graph", choices=fixtures())
    replay.add_argument("--method", choices=METH, default="rotor-zero")
    replay.add_argument("--key", type=int, default=0, help="PRNG seed, or initial index for rotor-offset")
    replay.add_argument("--moves", type=int, default=16)
    args = parser.parse_args()
    try:
        if args.action == "bench":
            run_bench(args.output)
        else:
            if args.moves < 1:
                raise ValueError("--moves must be positive")
            trace(args)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
