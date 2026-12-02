"""Exhaust all 5-node labelled DAGs compatible with a fixed topological order."""
from collections import Counter
from itertools import permutations, product
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from loom import analyze, graph

NAMES = "ABCDE"


def runtime(declarations, target):
    classes = {"object": object}
    def build(name):
        if name not in classes:
            bases = tuple(build(base) for base in declarations[name])
            methods = {"emit": name} if name in "BCD" else {}
            classes[name] = type(name, bases, methods)
        return classes[name]
    try:
        cls = build(target)
    except TypeError:
        return None, None, classes
    return [c.__name__ for c in cls.__mro__], getattr(cls, "emit", None), classes


def verify_trace(report, declarations, python_classes):
    trace = report["trace"]
    name = trace["class"]
    bases = declarations[name] or ["object"]
    rows = {f"MRO({base})": [c.__name__ for c in python_classes[base].__mro__] for base in bases}
    rows[f"bases({name})"] = list(bases)
    assert rows == trace["rows"], (trace, rows)
    for step in trace["steps"]:
        heads = list(dict.fromkeys(row[0] for row in rows.values()))
        allowed = next(h for h in heads if all(h not in row[1:] for row in rows.values()))
        assert allowed == step["take"]
        assert [b["head"] for b in step["blocked"]] == heads[:heads.index(allowed)]
        for block in step["blocked"]:
            assert_witness(block, rows)
        consumed = [label for label, row in rows.items() if row[0] == allowed]
        assert consumed == step["consumed"]
        for label in consumed:
            rows[label].pop(0)
            if not rows[label]:
                del rows[label]
    if report["ok"]:
        assert not rows
        for base in bases:
            indices = [report["order"].index(c.__name__) for c in python_classes[base].__mro__]
            assert indices == sorted(indices)
    else:
        assert report["remaining"] == rows
        assert set(row[0] for row in rows.values()) == {b["head"] for b in report["blocked"]}
        for block in report["blocked"]:
            assert_witness(block, rows)
        cycle = report["precedence_cycle"]
        assert cycle and len({edge["before"] for edge in cycle}) == len(cycle)
        for index, edge in enumerate(cycle):
            assert edge["after"] == cycle[(index + 1) % len(cycle)]["before"]
            row = rows[edge["row"]]
            assert row.index(edge["before"]) < row.index(edge["after"])


def assert_witness(block, rows):
    matches = {k: row[0] for k, row in rows.items() if block["head"] in row[1:]}
    assert matches and {x["row"]: x["before"] for x in block["by"]} == matches


def main():
    choices = [[list(p) for length in range(i + 1) for p in permutations(NAMES[:i], length)]
               for i in range(len(NAMES))]
    counts = Counter()
    perl_cases = []
    for i, parents in enumerate(product(*choices)):
        declarations = dict(zip(NAMES, parents))
        classes = graph({"classes": {n: {"bases": b, "methods": ["emit"] if n in "BCD" else []}
                                      for n, b in declarations.items()}})
        report = analyze(classes, "E", "emit", trace=True)
        actual, owner, python_classes = runtime(declarations, "E")
        assert report["ok"] == (actual is not None), declarations
        assert report.get("order") == actual and report.get("owner") == owner, declarations
        verify_trace(report, declarations, python_classes)
        counts["valid" if report["ok"] else "conflict"] += 1
        if i % 37 == 0:
            perl_cases.append(({"classes": declarations, "target": "E"}, actual[:-1] if actual else None))
    inputs = "".join(json.dumps(case) + "\n" for case, _ in perl_cases)
    command = subprocess.run(["perl", str(HERE / "perl_oracle.pl")], input=inputs,
                             capture_output=True, text=True, check=True)
    perl = [json.loads(line) for line in command.stdout.splitlines()]
    assert perl == [order for _, order in perl_cases]
    print("CPython", platform.python_version(), "ordered DAG descriptions:", sum(counts.values()))
    print("Exact MRO + method owner:", counts["valid"], "; matching rejections:", counts["conflict"])
    print("All examined trace decisions, tail witnesses, closed precedence loops and parent subsequences matched.")
    print("Perl", subprocess.check_output(["perl", "-e", "print $^V"], text=True),
          "C3 on every 37th description:", len(perl_cases),
          f"({sum(value is None for value in perl)} conflicts); Python's implicit object excluded.")


if __name__ == "__main__":
    main()
