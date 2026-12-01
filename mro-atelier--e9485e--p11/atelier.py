"""Explain C3 linearization and ordinary cooperative method dispatch from class declarations."""
import argparse
import json
import keyword
import sys
from collections import defaultdict, deque
from pathlib import Path


def distinct_keys(pairs):
    merged = {}
    for key, value in pairs:
        if key in merged:
            raise ValueError(f"duplicate JSON key: {key!r}")
        merged[key] = value
    return merged


def identifier(value):
    return isinstance(value, str) and value.isidentifier() and not keyword.iskeyword(value)


def method_name(value):
    if not identifier(value) or value.startswith("__"):
        raise ValueError(f"expected ordinary method name: {value!r}")
    return value


def declarations(document):
    if not isinstance(document, dict) or set(document) != {"classes"}:
        raise ValueError("expected a JSON object with a classes field")
    classes = document["classes"]
    if not isinstance(classes, dict):
        raise ValueError("classes must map class names to declarations")
    result = {"object": {"bases": [], "methods": {}}}
    for name, body in classes.items():
        if not identifier(name) or name == "object":
            raise ValueError(f"invalid or reserved class name: {name!r}")
        if not isinstance(body, dict) or set(body) - {"bases", "methods"}:
            raise ValueError(f"{name}: expected bases and/or methods")
        bases = body.get("bases", [])
        methods = body.get("methods", {})
        if not isinstance(bases, list) or not all(identifier(b) for b in bases):
            raise ValueError(f"{name}: bases must be a list of class names")
        if len(bases) != len(set(bases)):
            raise ValueError(f"{name}: duplicate direct base")
        if not isinstance(methods, dict):
            raise ValueError(f"{name}: methods must be an object")
        for method, mode in methods.items():
            method_name(method)
            if mode not in ("super", "return"):
                raise ValueError(f"{name}.{method}: expected super or return")
        result[name] = {"bases": bases or ["object"], "methods": methods}
    for name, body in result.items():
        for base in body["bases"]:
            if base not in result:
                raise ValueError(f"{name}: unknown base {base!r}")
    return result


class Impossible(Exception):
    def __init__(self, reason):
        self.reason = reason


def walk(graph, start):
    """Yield nodes in dependency order; also return a directed cycle if found."""
    done = set()
    positions = {start: 0}
    path = [start]
    stack = [iter(graph[start])]
    while stack:
        child = next(stack[-1], None)
        if child is None:
            node = path.pop()
            stack.pop()
            del positions[node]
            done.add(node)
            yield node, None
        elif child in positions:
            yield None, path[positions[child]:] + [child]
            return
        elif child not in done:
            positions[child] = len(path)
            path.append(child)
            stack.append(iter(graph[child]))


def conflict(remaining):
    """A directed cycle of adjacent constraints is a certificate of impossibility."""
    sources = defaultdict(list)
    graph = defaultdict(dict)
    for origin, queue in remaining.items():
        for before, after in zip(queue, list(queue)[1:]):
            graph[before][after] = None
            sources[before, after].append(origin)
    for node in list(graph):
        for _, cycle in walk(graph, node):
            if cycle:
                return [
                    {"before": a, "after": b, "sources": sources[a, b]}
                    for a, b in zip(cycle, cycle[1:])
                ]
    raise AssertionError("blocked C3 merge without a precedence cycle")


def merge(name, bases, orders, trace):
    sequences = {f"mro:{base}": deque(orders[base]) for base in bases}
    sequences[f"bases:{name}"] = deque(bases)
    result, steps = [name], []
    while any(sequences.values()):
        tails = {item for seq in sequences.values() for item in list(seq)[1:]}
        chosen = next((seq[0] for seq in sequences.values() if seq and seq[0] not in tails), None)
        if trace or chosen is None:
            queues = {source: list(seq) for source, seq in sequences.items() if seq}
        if chosen is None:
            raise Impossible({"kind": "precedence_conflict", "at": name, "prefix": result,
                              "remaining": queues, "cycle": conflict(queues)})
        if trace:
            steps.append({"queues": queues, "take": chosen})
        result.append(chosen)
        for seq in sequences.values():
            if seq and seq[0] == chosen:
                seq.popleft()
    return result, steps


def analyze(classes, name, trace=False):
    if name not in classes:
        return {"class": name, "status": "absent"}
    parents = {c: info["bases"] for c, info in classes.items()}
    orders = {"object": ["object"]}
    events = {}
    try:
        for node, cycle in walk(parents, name):
            if cycle:
                raise Impossible({"kind": "inheritance_cycle", "cycle": cycle})
            if node != "object":
                orders[node], steps = merge(node, parents[node], orders, trace)
                if trace:
                    events[node] = steps
    except Impossible as exc:
        response = {"class": name, "status": "invalid", "error": exc.reason}
    else:
        response = {"class": name, "status": "ok", "mro": orders[name]}
    if trace:
        response["completed_merges"] = events
    return response


def dispatch(classes, order, method):
    scanned, calls = [], []
    for owner in order:
        scanned.append(owner)
        action = classes[owner]["methods"].get(method)
        if action:
            calls.append(owner)
            if action == "return":
                return {"owner": calls[0], "calls": calls, "searched": scanned, "end": "return"}
    return {"owner": calls[0] if calls else None, "calls": calls, "searched": scanned,
            "end": "missing_super_target" if calls else "missing_method"}


def available(classes, report):
    return {method for c in report.get("mro", ()) for method in classes[c]["methods"]}


def describe(classes, name, methods=None, steps=False):
    result = analyze(classes, name, steps)
    if result["status"] == "ok":
        selected = sorted(available(classes, result)) if methods is None else methods
        result["dispatch"] = {m: dispatch(classes, result["mro"], m) for m in selected}
    return result


def compare(before, after, name, methods=None):
    old, new = analyze(before, name), analyze(after, name)
    if methods is None:
        methods = sorted(available(before, old) | available(after, new))
    else:
        methods = list(dict.fromkeys(methods))
    changed_methods = []
    for method in methods:
        pair = []
        for classes, report in ((before, old), (after, new)):
            value = None
            if report["status"] == "ok":
                outcome = dispatch(classes, report["mro"], method)
                value = {k: outcome[k] for k in ("owner", "calls", "end")}
            pair.append(value)
        if pair[0] != pair[1]:
            changed_methods.append({"method": method, "before": pair[0], "after": pair[1]})
    status_changed = old["status"] != new["status"]
    mro_changed = old.get("mro") != new.get("mro")
    diagnosis_changed = old.get("error") != new.get("error")
    return {"class": name, "changed": bool(status_changed or mro_changed or diagnosis_changed or changed_methods),
            "status_changed": status_changed, "mro_changed": mro_changed,
            "diagnosis_changed": diagnosis_changed, "before": old, "after": new, "dispatch_changes": changed_methods}



def impact(before, after, methods=None):
    """Find changed declarations and compare all receivers that can inherit from them."""
    declarations_changed = []
    children = defaultdict(set)
    names = (before.keys() | after.keys()) - {"object"}
    for name in sorted(names):
        old, new = before.get(name), after.get(name)
        for body in (old, new):
            if body:
                for base in body["bases"]:
                    children[base].add(name)
        if old == new:
            continue
        if old is None or new is None:
            kind = "added" if old is None else "removed"
            declarations_changed.append({"class": name, "change": kind})
            continue
        change = {"class": name, "change": "modified"}
        if old["bases"] != new["bases"]:
            change["bases"] = {"before": old["bases"], "after": new["bases"],
                               "reordered_only": set(old["bases"]) == set(new["bases"])}
        if old["methods"] != new["methods"]:
            change["methods"] = {m: {"before": old["methods"].get(m), "after": new["methods"].get(m)}
                                 for m in sorted(old["methods"].keys() | new["methods"].keys())
                                 if old["methods"].get(m) != new["methods"].get(m)}
        declarations_changed.append(change)
    # Include inheritance edges from both versions, including receivers removed in the new graph.
    pending = [d["class"] for d in declarations_changed]
    candidates = set(pending)
    while pending:
        for child in children[pending.pop()] - candidates:
            candidates.add(child)
            pending.append(child)
    affected, unchanged = [], []
    for candidate in sorted(candidates):
        result = compare(before, after, candidate, methods)
        if result["changed"]:
            affected.append(result)
        else:
            unchanged.append(candidate)
    return {"changed": bool(affected), "declarations_changed": declarations_changed,
            "candidate_count": len(candidates), "outside_closure_count": len(names) - len(candidates),
            "receivers_changed": affected, "unchanged_candidates": unchanged}


def read(path):
    return declarations(json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=distinct_keys))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    verbs = parser.add_subparsers(dest="verb", required=True)
    inspect = verbs.add_parser("inspect", help="explain one receiver class")
    inspect.add_argument("file")
    inspect.add_argument("--steps", action="store_true", help="include all ancestral merge steps")
    diff = verbs.add_parser("diff", help="compare one receiver in two versions")
    batch = verbs.add_parser("impact", help="find affected receivers across both versions")
    for cmd in (diff, batch):
        cmd.add_argument("before")
        cmd.add_argument("after")
        cmd.add_argument("--fail-on-change", action="store_true", help="exit 1 on differences")
    for cmd in (inspect, diff):
        cmd.add_argument("receiver")
    for cmd in (inspect, diff, batch):
        cmd.add_argument("--method", action="append", help="focus on a method; repeatable")
    args = parser.parse_args()
    try:
        if args.method:
            for method in args.method:
                method_name(method)
        if args.verb != "impact" and not identifier(args.receiver):
            raise ValueError("receiver must be a class name")
        if args.verb == "inspect":
            result = describe(read(args.file), args.receiver, args.method, args.steps)
            code = 0 if result["status"] == "ok" else 1
        elif args.verb == "impact":
            result = impact(read(args.before), read(args.after), args.method)
            code = int(args.fail_on_change and result["changed"])
        else:
            result = compare(read(args.before), read(args.after), args.receiver, args.method)
            if result["before"]["status"] == result["after"]["status"] == "absent":
                raise ValueError(f"unknown receiver in both versions: {args.receiver}")
            code = int(args.fail_on_change and result["changed"])
    except (OSError, ValueError) as exc:
        parser.exit(2, f"mro-atelier: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
