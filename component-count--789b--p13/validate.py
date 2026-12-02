"""Reproducible semantic, differential, certificate-tamper and CLI tests."""
import copy
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from counter import count
from dimacs import parse
from replay import check


def make(n, clauses):
    text = f"p cnf {n} {len(clauses)}\n"
    text += "".join(" ".join(map(str, (*c, 0))) + "\n" for c in clauses)
    return parse(text.encode())


def oracle(instance):
    total = 0
    for bits in itertools.product((False, True), repeat=instance.variables):
        total += all(any(bits[abs(lit)-1] == (lit > 0) for lit in row)
                     for row in instance.rows)
    return total


def verified(instance, expected):
    report = count(instance)
    assert int(report["models"]) == expected and int(check(instance, report)["models"]) == expected
    return report


def must_fail(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("expected rejection")


def exercise():
    named = [
        ("empty universe", 0, [], 1), ("zero clauses", 15, [], 32768),
        ("empty clause", 4, [()], 0), ("opposite units", 4, [(1,), (-1,)], 0),
        ("tautology only", 4, [(2, -2)], 16),
        ("satisfaction releases variable", 3, [(1,), (1, 2)], 4),
        ("unit chain and spare", 5, [(1,), (-1, 2), (-2, 3), (-3, 4)], 2),
        ("disconnected xor and or", 5, [(1, 2), (-1, -2), (3, 4)], 12),
        ("duplicates and tautology", 4, [(1, 1, 2), (2, 1), (3, -3)], 12),
        ("pure literal must branch", 2, [(1, 2)], 3),
        ("gated residual components", 5, [(1, 2, 3), (1, 4, 5), (-1, 2), (-1, 4)], 13),
        ("mixed unsatisfiable factor", 4, [(1,2),(1,-2),(-1,2),(-1,-2),(3,4)], 0),
        ("big integer", 1000, [(1,)], 1 << 999),
    ]
    counts = {}
    for label, n, rows, expected in named:
        report = verified(make(n, rows), expected)
        counts[label] = report["models"]
        if label == "gated residual components":
            assert report["stats"]["products"] > 0
    clauses = [tuple(sign*i for i, sign in enumerate(signs, 1) if sign)
               for signs in itertools.product((-1, 0, 1), repeat=2)]
    for mask in range(1 << len(clauses)):
        instance = make(2, [c for i, c in enumerate(clauses) if mask >> i & 1])
        verified(instance, oracle(instance))
    rng = random.Random(45913)
    random_counts = []
    for i in range(500):
        n = rng.randrange(1, 10)
        rows = [tuple(rng.choice((-1, 1)) * rng.randrange(1, n+1)
                      for _ in range(rng.randint(0 if i % 17 == 0 else 1, 5)))
                for _ in range(rng.randrange(0, 20))]
        instance = make(n, rows)
        random_counts.append(verified(instance, oracle(instance))["models"])
    bad_inputs = [b"", b"p cnf 2 1\n1", b"p cnf 0 1\n1 0", b"p cnf 3 2\n1 0",
                  b"1 0", b"p cnf 1 0\np cnf 1 0", b"p cnf 1 1\nq 0",
                  b"c p show 1 0\np cnf 1 0", b"c t wmc\np cnf 2 0", b"p cnf -2 0"]
    for data in bad_inputs:
        must_fail(lambda: parse(data))
    multi = parse(b"c text\r\np cnf 3 2\n1\nc break\n2 0 -3 0")
    verified(multi, 3)
    example = parse(Path("examples/profile.cnf").read_bytes())
    for name in ["claimed count", "witness", "hash", "unit", "free factor",
                 "missing variable", "shared variable", "loop", "invalid leaf", "junk node"]:
        bad = copy.deepcopy(count(example))
        reduction = next(s for s in bad["nodes"] if s["op"] == "reduce" and s["units"])
        product = next(s for s in bad["nodes"] if s["op"] == "product")
        if name == "claimed count":
            bad["models"] = "1"
        elif name == "witness":
            bad["witness"] = list(range(1, 13))
        elif name == "hash":
            bad["input_sha256"] = "0"*64
        elif name == "unit":
            reduction["units"] = [99]
        elif name == "free factor":
            reduction["free"] += 1
        elif name == "missing variable":
            product["factors"][0]["variables"].pop()
        elif name == "shared variable":
            product["factors"][0]["variables"] += product["factors"][1]["variables"][:1]
        elif name == "loop":
            bad["nodes"][bad["root"]]["child"] = bad["root"]
        elif name == "invalid leaf":
            bad["nodes"][0]["op"] = "conflict"
        else:
            bad["nodes"].append({"op": "true"})
        must_fail(lambda: check(example, bad))
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "profile.json"
        cnf = "examples/profile.cnf"
        def cli(*args, expect=0):
            result = subprocess.run([sys.executable, "component_count.py", *args],
                                    capture_output=True, text=True)
            assert result.returncode == expect, result.stderr
            if expect == 0:
                return json.loads(result.stdout)
            assert "error:" in result.stderr and "Traceback" not in result.stderr
        cli("count", cnf, "-o", target)
        assert cli("check", cnf, target)["models"] == "288"
        original = target.read_bytes()
        cli("count", cnf, "-o", target, "--max-nodes", "1", expect=2)
        assert target.read_bytes() == original
        cli("count", cnf, "-o", cnf, expect=2)
        other = Path(tmp) / "other.cnf"
        other.write_text("p cnf 2 0\n")
        cli("check", other, target, expect=2)
        other.write_text("p cnf 15000 0\n")
        cli("count", other, "-o", target)
        assert len(cli("check", other, target)["models"]) == 4516
    return {"boundaries": counts, "two_variable_all_clause_subsets": 512,
            "random": {"oracle": "literal evaluation over every assignment",
                       "seed": 45913, "cases": len(random_counts),
                       "nonzero": sum(x != "0" for x in random_counts),
                       "counts_sha256": hashlib.sha256(" ".join(random_counts).encode()).hexdigest()},
            "malformed_inputs_rejected": len(bad_inputs), "report_mutations_rejected": 10,
            "cli": ["export and reopen", "budget preserves prior report", "reject input overwrite",
                    "reject mismatched input", "15000 declared free variables"]}


if __name__ == "__main__":
    print(json.dumps(exercise(), indent=2))
