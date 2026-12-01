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


def solve(arena, equations, decision_only=False):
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
                    if not decision_only:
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
            if decision_only:
                return False
            nodes, terms = encode(arena, [left, right])
            return {"status": "conflict", "kind": kind, "line": eq.line, "path": list(path),
                    "positions": locate(eq, path), "derivation": proof, "nodes": nodes, "terms": terms,
                    "core_lines": [e.line for e in equations if e.line <= eq.line]}
    if decision_only:
        return True
    domain = sorted(bindings, key=lambda n: arena.nodes[n][0])
    images = [normalize(arena, bindings[n], bindings, cache) for n in domain]
    nodes, indices = encode(arena, images)
    return {"status": "solved", "nodes": nodes,
            "bindings": {arena.nodes[n][0]: t for n, t in zip(domain, indices)}}


def minimize(arena, prefix):
    """Try deleting blocks, subdividing only blocks containing a necessary line."""
    live = {eq.line for eq in prefix}
    todo = [[eq.line for eq in prefix]]
    while todo:
        block = todo.pop()
        trial = live.difference(block)
        if not solve(arena, [e for e in prefix if e.line in trial], decision_only=True):
            live = trial
        elif len(block) > 1:
            mid = len(block) // 2
            todo.extend([block[mid:], block[:mid]])
    return [e for e in prefix if e.line in live]


def render(source, result):
    """Show short terms inline; switch long images to shared DAG references."""
    texts = []
    for i, node in enumerate(result["nodes"]):
        children = [texts[c] for c in node["args"]]
        size = len(node["name"]) + sum(map(len, children)) + 2 * len(children)
        if size > 96 or any("@" in child for child in children):
            texts.append(f"@{i}")
        else:
            texts.append(node["name"] + ("(" + ", ".join(children) + ")" if children else ""))
    lines = []
    if result["status"] == "solved":
        lines.append("Most-general finite-tree substitution")
        lines.extend(f"  {name} = {texts[i]}" for name, i in result["bindings"].items())
        if not result["bindings"]:
            lines.append("  identity (all variables remain free)")
    else:
        n = result["line"]
        left, right = [texts[i] for i in result["terms"]]
        pos = result["positions"]
        path = ".".join(map(str, result["path"])) or "root"
        lines.append(f"Conflict at line {n}, columns {pos['left']['column']} and {pos['right']['column']} (path {path})")
        lines.append(f"  {left} = {right}")
        if result["kind"] == "occurs":
            lines.append("  A variable occurs inside its own proposed image; a finite tree cannot satisfy this equation.")
        else:
            lines.append("  The two constructors have different names or arities.")
        raw = source.splitlines()
        lines.append("Necessary equations in this conflict")
        lines.extend(f"  {i:>4} | {raw[i-1]}" for i in result["core_lines"])
        if result["derivation"]:
            lines.append("Bindings used in the derivation")
            for step in result["derivation"]:
                path = ".".join(map(str, step["path"])) or "root"
                lines.append(f"  line {step['line']}, path {path}: bind {step['bind']}")
    for i, node in enumerate(result["nodes"]):
        if texts[i] == f"@{i}":
            args = ", ".join(texts[c] for c in node["args"])
            lines.append(f"  @{i} = {node['name']}({args})")
    return "\n".join(lines)


def run(source):
    arena, equations = parse(source)
    result = solve(arena, equations)
    if result["status"] == "conflict":
        prefix = [eq for eq in equations if eq.line <= result["line"]]
        result = solve(arena, minimize(arena, prefix))
    return {"format": "unifytrace/1", "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
            **result}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", help="UTF-8 equation file or - for stdin")
    p.add_argument("--explain", action="store_true", help="print a human-readable derivation instead of JSON")
    args = p.parse_args()
    try:
        source = (sys.stdin.buffer.read() if args.source == "-" else Path(args.source).read_bytes()).decode("utf-8")
        result = run(source)
    except (InputError, OSError, UnicodeError) as exc:
        print(exc, file=sys.stderr)
        return 2
    print(render(source, result) if args.explain else json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] == "conflict")


if __name__ == "__main__":
    sys.exit(main())
