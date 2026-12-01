"""Find a finite-tree MGU using elimination and structural decomposition."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import sys

from syntax import InputError, parse


def normalize(arena, root, bindings, cache):
    stack = [(root, False)]
    while stack:
        node, finish = stack.pop()
        if node in cache:
            continue
        name, children = arena.nodes[node]
        deps = (bindings[node],) if node in bindings else children
        if finish:
            cache[node] = (cache[deps[0]] if node in bindings
                           else arena.make(name, [cache[c] for c in children]))
        else:
            stack.append((node, True))
            stack.extend((c, False) for c in deps if c not in cache)
    return cache[root]


def encode(arena, roots):
    """Topological DAG records keep repeated subtrees shared on disk."""
    ids = sorted(arena.reachable(roots))
    index = {old: new for new, old in enumerate(ids)}
    return [{"name": arena.nodes[n][0], "args": [index[c] for c in arena.nodes[n][1]]}
            for n in ids], [index[r] for r in roots]


def locate(eq, path):
    out = {}
    for side in ("left", "right"):
        p = path
        while (side, p) not in eq.positions:
            p = p[:-1]
        out[side] = {"column": eq.positions[side, p], "source_path": list(p)}
    return out


def solve(arena, equations):
    bindings = {}
    proof = []
    cache = {}
    for eq in equations:
        pending = deque([(eq.left, eq.right, ())])
        decomposed = set()
        while pending:
            left, right, path = pending.popleft()
            left = normalize(arena, left, bindings, cache)
            right = normalize(arena, right, bindings, cache)
            if left == right or (left, right) in decomposed:
                continue
            a, ac = arena.nodes[left]
            b, bc = arena.nodes[right]
            if arena.variable(left) or arena.variable(right):
                var, image = (left, right) if arena.variable(left) else (right, left)
                if var not in arena.reachable([image]):
                    proof.append({"line": eq.line, "path": list(path), "bind": arena.nodes[var][0]})
                    bindings[var] = image
                    cache.clear()
                    continue
                kind = "occurs"
            elif a == b and len(ac) == len(bc):
                decomposed.add((left, right))
                pending.extend((x, y, path + (i,)) for i, (x, y) in enumerate(zip(ac, bc), 1))
                continue
            else:
                kind = "constructor"
            nodes, terms = encode(arena, [left, right])
            return {"status": "conflict", "kind": kind, "line": eq.line, "path": list(path),
                    "positions": locate(eq, path), "derivation": proof, "nodes": nodes, "terms": terms,
                    "core_lines": [e.line for e in equations if e.line <= eq.line]}
    domain = sorted(bindings, key=lambda n: arena.nodes[n][0])
    images = [normalize(arena, bindings[n], bindings, cache) for n in domain]
    nodes, indices = encode(arena, images)
    return {"status": "solved", "nodes": nodes,
            "bindings": {arena.nodes[n][0]: t for n, t in zip(domain, indices)}}


def run(source):
    arena, equations = parse(source)
    return {"format": "unifytrace/1", "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
            **solve(arena, equations)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", help="UTF-8 equation file or - for stdin")
    args = p.parse_args()
    try:
        source = sys.stdin.read() if args.source == "-" else Path(args.source).read_text(encoding="utf-8")
        result = run(source)
    except (InputError, OSError, UnicodeError) as exc:
        print(exc, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] == "conflict")


if __name__ == "__main__":
    sys.exit(main())
