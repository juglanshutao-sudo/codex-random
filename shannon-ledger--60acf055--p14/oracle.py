"""Offline truth-table oracle for all three-variable functions, under each order."""
from itertools import permutations, product
from ledger import analyze


def normal_form(rows, dnf):
    terms = []
    for row in rows:
        terms.append("(" + (" & " if dnf else " | ").join(
            ("" if bit == dnf else "!") + name for name, bit in zip("abc", row)) + ")")
    return (" | " if dnf else " & ").join(terms) or ("0" if dnf else "1")


def evaluate_export(node, graph, values):
    while node > 1:
        item = graph[node]
        node = item["high" if values[item["variable"]] else "low"]
    return node


def main():
    rows = list(product((0, 1), repeat=3))
    orders = [list(o) for o in permutations("abc")]
    comparisons = 0
    for mask in range(256):
        outputs = [(mask >> i) & 1 for i in range(8)]
        case = dict(variables=list("abc"), orders=orders,
                    left=normal_form((r for r, bit in zip(rows, outputs) if bit), True),
                    right=normal_form((r for r, bit in zip(rows, outputs) if not bit), False))
        for report in analyze(case, None, 10000, 10000)["runs"]:
            a, b = (report["roots"][side] for side in ("left", "right"))
            graph = {n["id"]: n for n in report["nodes"]}
            assert a == b and report["equivalent"] and report["counterexample"] is None
            assert a["models"] == str(sum(outputs)) and report["roots"]["difference"]["id"] == 0
            assert len(graph) == a["decisions"]
            for row, bit in zip(rows, outputs):
                assert evaluate_export(a["id"], graph, dict(zip("abc", row))) == bit
                comparisons += 1
    print(f"256 truth tables x 6 orders: 1536 canonical DNF/CNF pairs")
    print(f"{comparisons} exported-graph truth values match the bit-mask oracle")


if __name__ == "__main__":
    main()
