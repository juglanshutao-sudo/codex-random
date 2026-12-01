"""Run the frozen protocol and emit a deterministic JSON result, even on failure."""
from dataclasses import asdict
from itertools import product
import hashlib
import json

from corridor import band, full


def words(max_length):
    return ["".join(chars) for n in range(max_length + 1)
            for chars in product("ab", repeat=n)]


def neighbors(word):
    for j, char in enumerate(word):
        yield word[:j] + word[j+1:]
        yield word[:j] + ("b" if char == "a" else "a") + word[j+1:]
    for j in range(len(word) + 1):
        for char in "ab":
            yield word[:j] + char + word[j:]


def edit_graph(source, max_steps):
    """Expand all reachable words exactly by layers. Intermediate lengths are unrestricted."""
    depth = {source: 0}
    layer = {source}
    for step in range(1, max_steps + 1):
        unseen = {w for v in layer for w in neighbors(v) if w not in depth}
        depth.update(dict.fromkeys(unseen, step))
        layer = unseen
    return depth


def fixtures():
    for n in (256, 512, 1024):
        left = "abcd" * (n // 4)
        changed = list(left)
        for j in range(0, n, n // 4):
            changed[j] = "#"
        yield "near", left, "".join(changed), 4, 4, True
        yield "far", "a"*n, "b"*n, 4, n, True
    yield "full-width", "abcd"*64, "dbca"*64, 256, None, False
    for k in (3, 4):
        a = "ab"*40
        for left, right in ((a, a+"zzzz"), (a+"zzzz", a)):
            yield "length-gap", left, right, k, 4, False
    yield "shift", "x"+"abcdef"*30, "abcdef"*30+"x", 2, 2, False
    yield "empty", "", "", 0, 0, False
    yield "single-nonempty", "", "🙂", 0, 1, False
    yield "zero-equal", "abc", "abc", 0, 0, False
    yield "zero-different", "abc", "axc", 0, 1, False
    yield "combining-mark", "é", "e\u0301", 1, 2, False
    yield "emoji", "🙂🌕", "🌕", 1, 1, False


def run():
    failures = []
    checks = [{"k": k, "queries": 0, "accepted": 0, "mismatches": 0} for k in range(7)]
    all_words = words(5)
    for a in all_words:
        for b in all_words:
            distance = full(a, b).distance
            for row in checks:
                k = row["k"]
                actual = band(a, b, k).distance
                expected = distance if distance <= k else None
                row["queries"] += 1
                row["accepted"] += actual is not None
                if actual != expected:
                    row["mismatches"] += 1
                    if row["mismatches"] == 1:
                        failures.append(["exhaustive", a, b, k, actual, expected])

    graph_checks = 0
    graph_mismatches = 0
    for a in words(3):
        depths = edit_graph(a, 3)
        for b in words(3):
            graph_checks += 1
            if depths.get(b) != full(a, b).distance:
                graph_mismatches += 1
                failures.append(["graph", a, b, depths.get(b), full(a, b).distance])

    conditions = []
    corpus = hashlib.sha256()
    for name, a, b, k, known, primary in fixtures():
        corpus.update((json.dumps([name, a, b, k, known, primary]) + "\n").encode("ascii"))
        reference = full(a, b)
        bounded = band(a, b, k)
        expected = reference.distance if reference.distance <= k else None
        correct = bounded.distance == expected and (known is None or known == reference.distance)
        if not correct:
            failures.append(["fixture", name, len(a), len(b), k, bounded.distance,
                             reference.distance, known])
        row = {"case": name, "m": len(a), "n": len(b), "k": k, "analytical": known,
               "correct": correct, "band": asdict(bounded), "full": asdict(reference)}
        if primary:
            row["work_gate"] = 20 * bounded.cells <= reference.cells
            row["slots_gate"] = 20 * bounded.peak_slots <= reference.peak_slots
            if not (row["work_gate"] and row["slots_gate"]):
                failures.append(["primary-workspace", name, len(a)])
        conditions.append(row)
    return {"protocol": "P04-v1", "exhaustive": checks, "fixtures": conditions,
            "fixture_sha256": corpus.hexdigest(), "graph_queries": graph_checks,
            "graph_mismatches": graph_mismatches, "failures": failures,
            "pass": not failures}


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    raise SystemExit(0 if result["pass"] else 1)
