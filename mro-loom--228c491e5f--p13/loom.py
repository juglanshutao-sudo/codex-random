"""Static C3 method resolution for ordinary declared classes."""
from collections import Counter, deque
import json


class InputError(ValueError):
    pass


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_graph(stream):
    return graph(json.load(stream, object_pairs_hook=unique_keys))


def names(value, where):
    if not isinstance(value, list) or any(not isinstance(x, str) or not x.isidentifier() for x in value):
        raise InputError(f"{where} must be an array of identifiers")
    return value


def graph(value):
    if not isinstance(value, dict) or set(value) != {"classes"} or not isinstance(value["classes"], dict):
        raise InputError('expected {"classes": {class_name: declaration, ...}}')
    result = {"object": ([], [])}
    for name, declaration in value["classes"].items():
        if not isinstance(name, str) or not name.isidentifier() or name == "object":
            raise InputError(f"invalid or reserved class name {name!r}")
        if isinstance(declaration, list):
            declaration = {"bases": declaration}
        if not isinstance(declaration, dict) or set(declaration) - {"bases", "methods"}:
            raise InputError(f"{name}: expected bases and/or methods")
        bases = names(declaration.get("bases", []), f"{name}.bases")
        methods = names(declaration.get("methods", []), f"{name}.methods")
        if len(set(methods)) != len(methods):
            raise InputError(f"{name}: duplicate method declaration")
        result[name] = (bases or ["object"], methods)
    return result


def dependencies(classes, target):
    """Iterative post-order keeps one completed entry per reachable class."""
    if target not in classes:
        return [], {"kind": "unknown-class", "at": target}
    result, done, active = [], set(), {}
    stack = [(target, 0)]
    while stack:
        name, index = stack[-1]
        bases = classes[name][0]
        if index == 0:
            active[name] = len(stack) - 1
            seen = set()
            for base in bases:
                if base in seen or base not in classes:
                    kind = "duplicate-base" if base in seen else "unknown-base"
                    return [], {"kind": kind, "at": name, "base": base, "path": [n for n, _ in stack]}
                seen.add(base)
        if index == len(bases):
            stack.pop()
            active.pop(name)
            done.add(name)
            result.append(name)
            continue
        base = bases[index]
        stack[-1] = (name, index + 1)
        if base in active:
            path = [n for n, _ in stack] + [base]
            return [], {"kind": "inheritance-cycle", "at": base, "cycle": path[active[base]:], "path": path}
        if base not in done:
            stack.append((base, 0))
    return result, None


def precedence_cycle(blocked):
    """One required predecessor per stuck head must eventually close a loop."""
    requires = {b["head"]: b["by"][0] for b in blocked}
    visited = {}
    path = []
    head = blocked[0]["head"]
    while head not in visited:
        visited[head] = len(path)
        path.append(head)
        head = requires[head]["before"]
    members = reversed(path[visited[head]:])
    return [{"before": requires[h]["before"], "after": h, "row": requires[h]["row"]}
            for h in members]


def merge(name, bases, inherited, explain):
    if len(bases) == 1 and not explain:
        return [name, *inherited[bases[0]]], None, None
    sequences = {f"MRO({b})": inherited[b] for b in bases}
    if bases:
        sequences[f"bases({name})"] = bases
    rows = {label: deque(seq) for label, seq in sequences.items()}
    tails = {label: set(seq[1:]) for label, seq in sequences.items()}
    tail_count = Counter(head for tail in tails.values() for head in tail)
    trace = {"class": name, "rows": dict(sequences), "steps": []} if explain else None
    order = [name]

    def blockers(heads):
        return [{"head": h, "by": [{"row": k, "before": row[0]} for k, row in rows.items() if h in tails[k]]}
                for h in heads]

    while rows:
        rejected = []
        for head in dict.fromkeys(row[0] for row in rows.values()):
            if not tail_count[head]:
                break
            rejected.append(head)
        else:
            blocked = blockers(rejected)
            return None, trace, {
                "kind": "precedence-conflict", "at": name, "prefix": order,
                "remaining": {k: list(row) for k, row in rows.items()}, "blocked": blocked,
                "precedence_cycle": precedence_cycle(blocked),
            }
        consumed = [label for label, row in rows.items() if row[0] == head]
        if explain:
            trace["steps"].append({"take": head, "consumed": consumed, "blocked": blockers(rejected)})
        order.append(head)
        for label in consumed:
            row = rows[label]
            row.popleft()
            if row:
                tails[label].remove(row[0])
                tail_count[row[0]] -= 1
            else:
                del rows[label]
    return order, trace, None


def analyze(classes, target, method=None, trace=False, all_merges=False):
    if not isinstance(target, str) or not target.isidentifier():
        raise InputError("target must be one class identifier")
    if method is not None and (not isinstance(method, str) or not method.isidentifier()):
        raise InputError("method must be one declared method identifier")
    sequence, error = dependencies(classes, target)
    report = {"target": target}
    if error:
        return {**report, "ok": False, **error}
    inherited = {}
    dependents = Counter(base for name in sequence for base in classes[name][0])
    if all_merges:
        report["ancestor_traces"] = []
    for name in sequence:
        bases = classes[name][0]
        explain = all_merges or (trace and name == target)
        order, steps, error = merge(name, bases, inherited, explain)
        if error:
            if trace and steps is None:
                _, steps, _ = merge(name, bases, inherited, True)
            if steps is not None:
                report["trace"] = steps
            return {**report, "ok": False, **error}
        inherited[name] = order
        if steps is not None:
            if name == target:
                report["trace"] = steps
            else:
                report["ancestor_traces"].append(steps)
        for base in bases:
            dependents[base] -= 1
            if not dependents[base]:
                del inherited[base]
    report.update(ok=True, order=inherited[target])
    if method is not None:
        providers = [name for name in inherited[target] if method in classes[name][1]]
        report.update(method=method, providers=providers, owner=providers[0] if providers else None)
    return report


def compare(before, after):
    delta = {"before": before, "after": after, "same": before == after}
    if before["ok"] and after["ok"]:
        a, b = before["order"], after["order"]
        ai, bi = {n: i for i, n in enumerate(a)}, {n: i for i, n in enumerate(b)}
        delta["removed"] = [n for n in a if n not in bi]
        delta["added"] = [n for n in b if n not in ai]
        delta["moved"] = [{"class": n, "from": ai[n], "to": bi[n]} for n in b if n in ai and ai[n] != bi[n]]
    return delta
