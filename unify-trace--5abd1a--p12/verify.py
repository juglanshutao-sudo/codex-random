"""Check a certificate with a separate class-merging finite-tree decision procedure."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import sys

from syntax import NAME, parse


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def classes(arena, equations, variables):
    """Return canonical term images for free classes, or None on clash/cycle."""
    size = len(arena.nodes)
    parent = list(range(size))
    rank = [1] * size
    shape = [None if arena.variable(i) else n for i, n in enumerate(arena.nodes)]

    def find(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    pending = deque((e.left, e.right) for e in equations)
    while pending:
        a, b = (find(i) for i in pending.popleft())
        if a == b:
            continue
        if rank[a] < rank[b]:
            a, b = b, a
        x, y = shape[a], shape[b]
        if x is not None and y is not None:
            if x[0] != y[0] or len(x[1]) != len(y[1]):
                return None
            pending.extend(zip(x[1], y[1]))
        parent[b] = a
        rank[a] += rank[b]
        shape[a] = x if x is not None else y

    normal = {}
    visiting = set()
    for root in {find(i) for i in range(size)}:
        stack = [(root, False)]
        while stack:
            i, finish = stack.pop()
            if i in normal:
                continue
            if shape[i] is None:
                normal[i] = i
                continue
            name, children = shape[i]
            if finish:
                normal[i] = arena.make(name, [normal[find(c)] for c in children])
                visiting.remove(i)
            elif i in visiting:
                return None
            else:
                visiting.add(i)
                stack.append((i, True))
                stack.extend((find(c), False) for c in children)
    return {v: normal[find(v)] for v in variables}


def decode(arena, records):
    require(type(records) is list, "nodes must be an array")
    out = []
    for i, node in enumerate(records):
        require(type(node) is dict, "node must be an object")
        name, args = node.get("name"), node.get("args")
        require(type(name) is str and NAME.fullmatch(name), "invalid node name")
        require(type(args) is list and all(type(c) is int and 0 <= c < i for c in args),
                "node arguments must refer to earlier nodes")
        require(not name.startswith("?") or not args, "variable has children")
        out.append(arena.make(name, [out[c] for c in args]))
    return out


def evaluate(arena, mapping, roots):
    """Simultaneous substitution: insert the image once at each variable."""
    value = {}
    for i in sorted(arena.reachable(roots)):
        name, children = arena.nodes[i]
        value[i] = mapping[i] if i in mapping else arena.make(name, [value[c] for c in children])
    return [value[r] for r in roots]


def check_solved(arena, equations, cert, variables):
    canonical = classes(arena, equations, variables)
    require(canonical is not None, "input has no finite-tree solution")
    nodes = decode(arena, cert.get("nodes"))
    mapping = {}
    require(type(cert.get("bindings")) is dict, "bindings must be an object")
    for name, i in cert["bindings"].items():
        require((name, ()) in arena.index and arena.index[name, ()] in variables,
                "binding domain must be an input variable")
        require(type(i) is int and 0 <= i < len(nodes), "bad binding root")
        mapping[arena.index[name, ()]] = nodes[i]
    used = {r for r in arena.reachable(mapping.values()) if arena.variable(r)}
    require(used <= variables and used.isdisjoint(mapping), "substitution is not idempotent or has fresh variables")
    roots = [t for e in equations for t in (e.left, e.right)]
    values = evaluate(arena, mapping, roots)
    require(values[::2] == values[1::2], "substitution does not solve the equations")
    # Every claimed binding must already hold in the free class model.
    images = evaluate(arena, canonical, list(mapping.values()))
    require(images == [canonical[v] for v in mapping], "substitution overspecializes the solution")


def required_pair(arena, equation, path, mapping):
    require(type(path) is list and all(type(i) is int and i >= 1 for i in path), "bad path")
    left, right = evaluate(arena, mapping, [equation.left, equation.right])
    for i in path:
        a, ac = arena.nodes[left]
        b, bc = arena.nodes[right]
        require(a == b and len(ac) == len(bc) and i <= len(ac), "path is not a constructor decomposition")
        left, right = ac[i-1], bc[i-1]
    return left, right


def replay(arena, subset, cert):
    equations = {e.line: e for e in subset}
    proof = cert.get("derivation")
    require(type(proof) is list, "missing conflict derivation")
    mapping = {}
    for step in proof:
        require(type(step) is dict and type(step.get("line")) is int
                and step["line"] in equations, "unknown derivation line")
        a, b = required_pair(arena, equations[step["line"]], step.get("path"), mapping)
        var, image = (a, b) if arena.nodes[a][0] == step.get("bind") else (b, a)
        require(arena.variable(var) and arena.nodes[var][0] == step.get("bind")
                and var not in arena.reachable([image]), "unjustified binding")
        # Compose once into each older image so that this replay is simultaneous.
        mapping.update(zip(list(mapping), evaluate(arena, {var: image}, list(mapping.values()))))
        mapping[var] = image
    eq = subset[-1]
    path = cert.get("path")
    pair = required_pair(arena, eq, path, mapping)
    positions = {}
    for side in ("left", "right"):
        source_path = tuple(path)
        while (side, source_path) not in eq.positions:
            source_path = source_path[:-1]
        positions[side] = {"column": eq.positions[side, source_path], "source_path": list(source_path)}
    # JSON's true and 1 carry different types despite Python equality.
    require(json.dumps(positions, sort_keys=True) == json.dumps(cert.get("positions"), sort_keys=True),
            "incorrect source positions")
    return pair


def check_conflict(arena, equations, cert, variables):
    by_line = {e.line: e for e in equations}
    lines = cert.get("core_lines")
    require(type(lines) is list and bool(lines) and all(type(i) is int and i in by_line for i in lines)
            and lines == sorted(set(lines)), "bad conflict source lines")
    subset = [by_line[i] for i in lines]
    require(classes(arena, subset, variables) is None, "conflict lines are satisfiable")
    for i in range(len(subset)):
        require(classes(arena, subset[:i] + subset[i+1:], variables) is not None, "redundant core line")
    require(type(cert.get("line")) is int and cert.get("line") == lines[-1], "conflict location is outside the last constraint")
    nodes = decode(arena, cert.get("nodes"))
    terms = cert.get("terms")
    require(type(terms) is list and len(terms) == 2
            and all(type(i) is int and 0 <= i < len(nodes) for i in terms), "bad witness roots")
    a, b = (nodes[i] for i in terms)
    require((a, b) == replay(arena, subset, cert), "witness terms disagree with source derivation")
    if cert.get("kind") == "occurs":
        var, image = (a, b) if arena.variable(a) else (b, a)
        require(arena.variable(var) and var != image and var in arena.reachable([image]), "invalid occurs witness")
    else:
        require(cert.get("kind") == "constructor", "unknown conflict kind")
        x, xc = arena.nodes[a]
        y, yc = arena.nodes[b]
        require(not arena.variable(a) and not arena.variable(b)
                and (x != y or len(xc) != len(yc)), "invalid constructor witness")


def check(source, cert):
    require(type(cert) is dict and cert.get("format") == "unifytrace/1", "unknown certificate format")
    require(cert.get("source_sha256") == hashlib.sha256(source.encode()).hexdigest(), "source digest mismatch")
    arena, equations = parse(source)
    variables = {i for i in range(len(arena.nodes)) if arena.variable(i)}
    if cert.get("status") == "solved":
        check_solved(arena, equations, cert, variables)
    else:
        require(cert.get("status") == "conflict", "unknown status")
        check_conflict(arena, equations, cert, variables)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("certificate")
    args = p.parse_args()
    try:
        source = Path(args.source).read_bytes().decode("utf-8")
        result = json.loads(Path(args.certificate).read_text(encoding="utf-8"))
        check(source, result)
    except (ValueError, OSError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 1
    print(f"verified {result['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
