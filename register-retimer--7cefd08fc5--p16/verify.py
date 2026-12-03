"""Compare the CLI's solver to finite enumeration and independent path arithmetic."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from random import Random
import subprocess
import sys

from check import Checker
from retimer import solve

HERE = Path(__file__).resolve().parent


def paths(model, start):
    """All simple paths beginning at start, plus single closures to start."""
    def visit(v, seen, trail):
        yield v, trail, False
        for e in model["edges"]:
            if e["from"] != v:
                continue
            end = e["to"]
            if end == start:
                yield end, trail + [e], True
            elif end not in seen:
                yield from visit(end, seen | {end}, trail + [e])
    yield from visit(start, {start}, [])


def path_data(model):
    data, cycles = [], []
    for start, delay in model["vertices"].items():
        for end, path, is_cycle in paths(model, start):
            ids = [e["id"] for e in path]
            if is_cycle:
                cycles.append(ids)
            else:
                d = Fraction(delay) + sum(Fraction(model["vertices"][e["to"]]) for e in path)
                data.append((start, end, ids, d))
    return data, cycles


def enumerate_best(model, data):
    # Generator places a spanning directed ring first. Both directions to
    # the first vertex have explicit paths. Their register sums bound r.
    vertices = list(model["vertices"])
    ring = [e["registers"] for e in model["edges"][:len(vertices)]]
    ranges = [range(-sum(ring[:j]), sum(ring[j:]) + 1) for j in range(1, len(vertices))]
    best, assignments = None, 0
    for rest in product(*ranges):
        r = dict(zip(vertices, (0,) + rest))
        counts = {e["id"]: e["registers"] + r[e["to"]] - r[e["from"]] for e in model["edges"]}
        if min(counts.values()) < 0:
            continue
        assignments += 1
        period = max(d for _, _, ids, d in data if all(counts[i] == 0 for i in ids))
        best = period if best is None else min(period, best)
    return best, assignments


def certificate(model, result, data, cycles):
    original = {e["id"]: e["registers"] for e in model["edges"]}
    by_id = {e["id"]: e for e in model["edges"]}
    target = Fraction(result["target"])
    assert target == Fraction(model["target"])

    def check_critical(critical, counts):
        candidates = [(s, t, ids, d) for s, t, ids, d in data if all(counts[i] == 0 for i in ids)]
        d = Fraction(critical["delay"])
        assert d == max(row[3] for row in candidates)
        assert (critical["from"], critical["to"], critical["edges"], d) in candidates

    check_critical(result["before"], original)
    if result["status"] == "feasible":
        r = result["potentials"]
        assert set(r) == set(model["vertices"]) and all(type(v) is int for v in r.values())
        counts = {}
        assert len(result["edges"]) == len(original)
        for e in result["edges"]:
            key, u, v = e["id"], e["from"], e["to"]
            assert (u, v) == (by_id[key]["from"], by_id[key]["to"])
            assert e["before"] == original[key]
            counts[key] = e["after"]
            assert counts[key] == original[key] + r[v] - r[u] >= 0
        assert set(counts) == set(original)
        for cycle in cycles:
            assert sum(counts[i] - original[i] for i in cycle) == 0
        check_critical(result["after"], counts)
        assert Fraction(result["after"]["delay"]) <= target
        return
    assert result["status"] == "infeasible"
    proof = result["witness"]
    bounds = proof["cycle"]
    assert bounds and sum(b["bound"] for b in bounds) == proof["sum"] < 0
    for i, b in enumerate(bounds):
        assert b["from"] == bounds[i - 1]["to"]
        u, v = b["to"], b["from"]
        reason = b["reason"]
        if reason["kind"] == "edge":
            e = by_id[reason["id"]]
            assert (e["from"], e["to"], e["registers"]) == (u, v, b["bound"])
        else:
            assert reason["kind"] == "timing"
            options = [(sum(original[i] for i in ids), -d, ids) for a, z, ids, d in data
                       if (a, z) == (u, v)]
            w, negative_d, _ = min(options)
            assert (w, negative_d, reason["path"]) in options
            assert w == reason["W"] == b["bound"] + 1
            assert -negative_d == Fraction(reason["D"]) > target


def make_graph(rng, n):
    vertices = {chr(65 + j): rng.randrange(1, 7) for j in range(n)}
    names = list(vertices)
    edges = []

    def add(u, v, w):
        edges.append({"id": f"w{len(edges)}", "from": names[u], "to": names[v], "registers": w})

    # Every zero wire goes forward, which makes all generated inputs valid.
    for i in range(n):
        add(i, (i + 1) % n, rng.randrange(int(i == n - 1), 3))
    for _ in range(rng.randrange(n + 1)):
        u, v = rng.randrange(n), rng.randrange(n)
        add(u, v, rng.randrange(int(u >= v), 3))
    return {"vertices": vertices, "edges": edges, "target": 1}


def interfaces():
    def run(raw, *args):
        p = subprocess.run([sys.executable, str(HERE / "retimer.py"), "-", *args],
                           input=raw, text=True, capture_output=True)
        assert not p.stderr, p.stderr
        return p.returncode, json.loads(p.stdout)

    for name, status, code in [("balance", "feasible", 0), ("impossible", "infeasible", 0),
                               ("zero-cycle", "invalid", 2)]:
        raw = (HERE / "examples" / f"{name}.json").read_text()
        rc, result = run(raw)
        assert (rc, result["status"]) == (code, status)
        if code == 0:
            model = json.loads(raw)
            certificate(model, result, *path_data(model))
        else:
            assert result["cycle_edges"] == ["mix_out", "round_out", "sum_out", "feedback"]
    assert run('{"vertices":{"Z":1,"Z":2},"edges":[],"target":5}')[0] == 2
    for raw in ("{", "[]", '{"vertices":{"x":true},"edges":[],"target":1}',
                '{"vertices":{"x":1},"edges":[{"id":"e","from":"q","to":"x","registers":0}],"target":2}'):
        assert run(raw)[0] == 2
    # Disconnected components and exact decimal equality.
    raw = '{"vertices":{"A":0.1,"B":0.2,"C":0.300001},"edges":[],"target":0.300001}'
    assert run(raw)[1]["status"] == "feasible"
    rc, failure = run(raw, "--target", "0.300000")
    assert rc == 0 and failure["witness"]["cycle"][0]["reason"]["D"] == "0.300001"


def final_interfaces():
    from tempfile import TemporaryDirectory

    def run(script, *args):
        p = subprocess.run([sys.executable, "-B", str(HERE / script), *map(str, args)],
                           text=True, capture_output=True)
        assert not p.stderr, p.stderr
        return p.returncode, json.loads(p.stdout)

    model = HERE / "examples/parallel.json"
    evidence = HERE / "evidence"
    for name, args, code in [
        ("v2/feasible.json", [], 0), ("v2/infeasible.json", ["--target", "2.249999"], 0),
        ("v2/tampered-count.json", [], 2), ("v2/tampered-path.json", ["--target", "2.249999"], 2),
        ("v3/optimal.json", [], 0), ("v3/tampered-gap.json", [], 2),
        ("v2/infeasible.json", [], 2)]:
        rc, verdict = run("check.py", model, evidence / name, *args)
        assert rc == code and verdict["status"] == ("verified" if code == 0 else "rejected")
    rc, answer = run("retimer.py", model, "--optimal")
    assert rc == 0 and answer["minimum_period"] == "2.25"
    assert answer == json.loads((evidence / "v3/optimal.json").read_text())
    edges = [{"id":"a", "from":"u", "to":"v", "registers":0},
             {"id":"b", "from":"v", "to":"u", "registers":1}]
    with TemporaryDirectory() as temp:
        model, report = Path(temp) / "input.json", Path(temp) / "result.json"
        for sample, best, lower in [
                ({"vertices":{"x":"0.000001"}, "edges":[], "target":1}, "0.000001", 0),
                ({"vertices":{"u":10**12, "v":10**12}, "edges":edges, "target":1},
                 2*10**12, "1999999999999.999999")]:
            model.write_text(json.dumps(sample))
            rc, result = run("retimer.py", model, "--optimal")
            assert rc == 0 and result["minimum_period"] == best and result["lower"]["target"] == lower
            report.write_text(json.dumps(result))
            assert run("check.py", model, report)[0] == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=7321)
    ap.add_argument("--graphs", type=int, default=72)
    ap.add_argument("--optimal", action="store_true", help="also compare optimal certificates and file checks")
    ap.add_argument("--raw", type=Path, help="write per-case results to this JSONL file")
    args = ap.parse_args()
    assert args.graphs >= 1
    rng = Random(args.seed)
    cases, counts = [], Counter()
    for i in range(args.graphs):
        model = make_graph(rng, 1 + i % 5)
        data, cycles = path_data(model)
        best, assignments = enumerate_best(model, data)
        targets = sorted({1, max(1, int(best) - 1), int(best), int(best) + 1, sum(model["vertices"].values())})
        row = {"case": i, "vertices": model["vertices"], "edges": model["edges"],
               "legal_assignments": assignments, "enumerated_minimum": int(best), "targets": {}}
        for t in targets:
            model["target"] = t
            result = solve(model)
            assert (result["status"] == "feasible") == (best <= t), (i, t, result)
            certificate(model, result, data, cycles)
            counts[result["status"]] += 1
            row["targets"][t] = result["status"]
        if args.optimal:
            report = solve(model, optimal=True)
            assert Fraction(report["minimum_period"]) == best
            Checker(model).check(report)
            for name in ("attainment", "lower"):
                half = report[name]
                certificate(dict(model, target=half["target"]), half, data, cycles)
            row["certified_minimum"] = report["minimum_period"]
            row["excluded_target"] = report["lower"]["target"]
            row["negative_sum"] = report["lower"]["witness"]["sum"]
        cases.append(row)
    interfaces()
    if args.optimal:
        final_interfaces()
    if args.raw:
        args.raw.write_text("".join(json.dumps(row) + "\n" for row in cases))
    extra = {"optimal_reports_checked": len(cases), "file_and_tamper_checks": "passed"} if args.optimal else {}
    print(json.dumps({**extra, "seed": args.seed, "graphs": len(cases), "targets": counts,
                      "legal_assignments": sum(r["legal_assignments"] for r in cases),
                      "certificate_and_cli_checks": "passed"}))


if __name__ == "__main__":
    main()
