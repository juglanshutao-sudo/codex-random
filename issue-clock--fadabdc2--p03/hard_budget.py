"""Exact hard-budget query and certificate verification under shared-unit issue constraints."""
import argparse
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path

from machine import MIXED, UNIT, validate
from oracle import exact
from replay import replay


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def request_info(graph, latencies, cap, resources):
    validate(graph, latencies, cap)
    if len(graph) > 8:
        raise ValueError("hard-budget queries support up to 8 nodes")
    if not isinstance(resources, dict):
        raise ValueError("resources must be an object keyed by unit name")
    for name, rule in resources.items():
        if not name or not isinstance(rule, dict) or set(rule) != {"ops", "gap"}:
            raise ValueError("each named resource requires ops and gap")
        ops = rule["ops"]
        if not isinstance(ops, list) or not ops or any(not isinstance(op, str) or op not in MIXED for op in ops):
            raise ValueError(f"unit {name}: expected nonempty list of known operations")
        if len(set(ops)) != len(ops) or type(rule["gap"]) is not int or rule["gap"] < 1:
            raise ValueError(f"unit {name}: need distinct operations and positive integer gap")
    return {"graph_sha256": sha256(canonical(graph).encode()).hexdigest(), "latencies": latencies,
            "cap": cap, "resources": {k: {"gap": v["gap"], "ops": sorted(v["ops"])} for k, v in resources.items()}}


def solve(graph, latencies, cap, resources):
    request = request_info(graph, latencies, cap, resources)
    reference = exact(graph, latencies, resources)
    frontier = reference["frontier"]
    attainable = next((point for point in frontier if point["peak"] <= cap), None)
    witness = None
    if attainable:
        witness = replay(graph, latencies, attainable["trace"], cap)
    return {"format": "issue-clock-budget-v1", "request": request,
            "status": "optimal" if witness else "infeasible",
            "legal_orders": reference["orders"], "minimum_peak": min(p["peak"] for p in frontier),
            "schedule": witness}


def permutation_scores(graph, latencies, resources):
    """Independent orders, cuts and timing. Pairwise unit gaps avoid oracle state reuse."""
    size = len(graph)
    edges = {(p, i) for i, item in enumerate(graph) for p in item["args"]}
    separation = [[0] * size for _ in graph]
    for rule in resources.values():
        members = [i for i, item in enumerate(graph) if item["op"] in rule["ops"]]
        for a in members:
            for b in members:
                separation[a][b] = max(separation[a][b], rule["gap"])
    for order in permutations(range(size)):
        index = {v: i for i, v in enumerate(order)}
        if any(index[a] >= index[b] for a, b in edges):
            continue
        starts, finishes = {}, {}
        peak = 0
        for slot, v in enumerate(order):
            release = [finishes[p] for p in graph[v]["args"]]
            unit_ready = [t + separation[p][v] for p, t in starts.items()]
            previous_slot = starts[order[slot - 1]] + 1 if slot else 0
            starts[v] = max([previous_slot] + release + unit_ready)
            finishes[v] = starts[v] + latencies[graph[v]["op"]]
            peak = max(peak, len({p for p, u in edges if index[p] <= slot < index[u]}))
        yield max(finishes.values()), peak


def verify_certificate(graph, latencies, cap, resources, cert):
    request = request_info(graph, latencies, cap, resources)
    if not isinstance(cert, dict) or cert.get("format") != "issue-clock-budget-v1" or canonical(cert.get("request")) != canonical(request):
        raise ValueError("certificate belongs to a different format, graph or query")
    count, minimum_peak, best = 0, len(graph), None
    for score in permutation_scores(graph, latencies, resources):
        count += 1
        minimum_peak = min(minimum_peak, score[1])
        if score[1] <= cap and (best is None or score < best):
            best = score
    if type(cert.get("legal_orders")) is not int or cert["legal_orders"] != count:
        raise ValueError("legal order count disagrees with independent enumeration")
    if type(cert.get("minimum_peak")) is not int or cert["minimum_peak"] != minimum_peak:
        raise ValueError("minimum peak disagrees with independent enumeration")
    expected_status = "optimal" if best else "infeasible"
    if cert.get("status") != expected_status or "schedule" not in cert:
        raise ValueError("certificate status differs from recomputed feasibility")
    record = cert["schedule"]
    if best is None:
        if record is not None:
            raise ValueError("infeasible certificate carries a schedule")
        return count
    if not isinstance(record, dict) or not isinstance(record.get("events"), list):
        raise ValueError("missing schedule events")
    events = record["events"]
    if any(not isinstance(e, dict) or type(e.get("node")) is not int or type(e.get("issue")) is not int for e in events):
        raise ValueError("malformed schedule events")
    trace = [(e["node"], e["issue"]) for e in events]
    observed = replay(graph, latencies, trace, cap)
    if canonical(record) != canonical(observed) or (observed["makespan"], observed["peak"]) != best:
        raise ValueError("witness replay or constrained optimum disagrees")
    for name, rule in resources.items():
        times = [t for i, t in trace if graph[i]["op"] in rule["ops"]]
        if any(b - a < rule["gap"] for a, b in zip(times, times[1:])):
            raise ValueError(f"witness violates unit {name} issue gap")
    return count


def main(argv):
    command = argv[0]
    p = argparse.ArgumentParser(prog=f"issue_clock.py {command}", description=__doc__)
    p.add_argument("graph", type=Path)
    if command == "check":
        p.add_argument("certificate", type=Path)
    p.add_argument("--cap", required=True, type=int, help="hard maximum live intermediate values")
    p.add_argument("--resources", type=Path, help="JSON named units, each with an ops list and positive gap in cycles")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--model", choices=["unit", "mixed"], default="mixed")
    group.add_argument("--latencies", help="JSON operation-to-cycles map")
    if command == "query":
        p.add_argument("--json", action="store_true", help="emit a complete certificate on stdout")
    args = p.parse_args(argv[1:])
    try:
        data = json.loads(args.graph.read_text())
        if not isinstance(data, dict) or "nodes" not in data:
            raise ValueError("expected JSON with a nodes array")
        graph = data["nodes"]
        latency = json.loads(args.latencies) if args.latencies is not None else {"unit": UNIT, "mixed": MIXED}[args.model]
        resources = json.loads(args.resources.read_text()) if args.resources else {}
        if command == "check":
            cert = json.loads(args.certificate.read_text())
            count = verify_certificate(graph, latency, args.cap, resources, cert)
            print(f"Verified {cert['status']} for cap {args.cap} across {count} legal orders.")
            return
        cert = solve(graph, latency, args.cap, resources)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    if args.json:
        print(json.dumps(cert, indent=2))
    elif cert["status"] == "infeasible":
        print(f"Infeasible at cap {args.cap}. Minimum achievable peak {cert['minimum_peak']} across {cert['legal_orders']} orders.")
    else:
        row = cert["schedule"]
        print(f"Optimum at cap {args.cap}: {row['makespan']} cycles, peak {row['peak']}, {cert['legal_orders']} legal orders.")
        print("issue → node   " + "  ".join(f"{e['issue']}→{e['node']}" for e in row["events"]))
