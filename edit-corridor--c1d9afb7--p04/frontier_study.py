"""Post-review follow-up. Report all registered fixtures, orders and directions."""
from dataclasses import asdict
import json

from corridor import band, frontier, full
from experiment import edit_graph, fixtures, words


def conditions():
    for name, a, b, k, known, _ in fixtures():
        yield "registered-"+name, a, b, k, known
    base = "a"*128
    for count in (4, 5):
        altered = "#"*count + base[count:]
        yield f"leading-{count}-substitutions", base, altered, 4, count
    # Every optimal alignment includes a deletion and insertion.
    for k in (1, 2, 3):
        yield "shift-around-boundary", "Xabcdef", "abcdefX", k, 2
    yield "off-diagonal-witness", "XXabcdefgh", "abcdefgh", 2, 2
    yield "wide-rejection", "a"*32, "b"*32, 31, 32


def run():
    failures = []
    checks = early_stops = mismatches = 0
    tiny = words(5)
    for a in tiny:
        # Substitution plus length correction suffices in <=5 steps.
        graph = edit_graph(a, 5)
        for b in tiny:
            exact = graph[b]
            for k in range(7):
                result = frontier(a, b, k)
                checks += 1
                early_stops += result.stop == "frontier"
                expected = exact if exact <= k else None
                if result.distance != expected:
                    mismatches += 1
                    if mismatches == 1:
                        failures.append(["edit-graph", a, b, k, expected, result.distance])

    records = []
    for name, a, b, k, known in conditions():
        for direction, left, right in (
            ("forward", a, b), ("swapped", b, a),
            ("reversed", a[::-1], b[::-1]), ("reversed-swapped", b[::-1], a[::-1])
        ):
            baseline = full(left, right)
            fixed = band(left, right, k)
            optimized = frontier(left, right, k)
            expected = baseline.distance if baseline.distance <= k else None
            correct = (known is None or known == baseline.distance) and (
                optimized.distance == fixed.distance == expected)
            record = dict(case=name, direction=direction, m=len(left), n=len(right), k=k,
                          full=asdict(baseline), band=asdict(fixed), frontier=asdict(optimized),
                          correct=correct)
            records.append(record)
            if not correct or optimized.cells > fixed.cells or optimized.peak_slots > fixed.peak_slots:
                failures.append(["paired-fixture", name, len(left), k, direction])
    return {"study": "P04-V3-exploratory", "graph_queries": checks, "graph_mismatches": mismatches,
            "graph_frontier_stops": early_stops, "fixtures": records, "failures": failures,
            "pass": not failures}


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    raise SystemExit(0 if result["pass"] else 1)
