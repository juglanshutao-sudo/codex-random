"""Run CLI samples, independent handwritten expansions and rename/diagnostic checks."""
import json
import operator
from pathlib import Path
import subprocess
import sys

from spindle import run

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"


def manual(expr, data):
    """Separate tiny interpreter for manually desugared JSON examples."""
    if isinstance(expr, int):
        return expr
    if isinstance(expr, str):
        return data[expr]
    op, *args = expr
    if op == "let":
        name, value, body = args
        return manual(body, data | {name: manual(value, data)})
    return {"+": operator.add, "-": operator.sub, "*": operator.mul}[op](
        manual(args[0], data), manual(args[1], data))


def execute(name):
    result = subprocess.run([sys.executable, "-B", str(HERE / "cli.py"), str(EXAMPLES / f"{name}.scm"),
                             "--json"], capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout)


def verify():
    programs = json.loads((EXAMPLES / "manual.json").read_text())
    contrasted = {"capture": 14, "definition": 52, "invoice": 54, "nested": 230, "dropped": 6}
    for example, expr in programs.items():
        code, (safe, naive) = execute(example)
        expected = manual(expr, {})
        assert code == 0 and safe["value"] == expected and naive["value"] == contrasted[example]
        assert all(ref["binding"] in safe["bindings"] for ref in safe["references"])
        print(f"{example:12} manual={expected:2} hygienic={safe['value']:2} naive={naive['value']:3}")
    _, (nested, _) = execute("nested")
    assert [c["macro"] for c in nested["calls"]] == ["m2", "m1", "m2", "m1"]
    assert [r["binding"] for r in nested["references"]] == ["v1", "v2", "v3"]
    assert nested["references"][0]["via"] == ["e2.x", "e1.item"]
    assert len({node["at"] for node in nested["bindings"].values() if node["origin"] != "source"}) == 1
    code, (safe, naive) = execute("unbound")
    assert code == 2 and safe["error"]["code"] == "unbound" and safe["error"]["at"] == "2:20"
    assert naive["value"] == 15

    names = ["tmp", "amount", "rebate", "local", "weight", "offer", "v1", "e1"]
    divergent = 0
    for caller in names:
        for private in names:
            program = f"(macro (add x) (let (({private} 3)) (+ {private} x)) (let (({caller} 9)) (add {caller})))"
            assert run(program)["value"] == 12
            difference = run(program, "naive")["value"] != 12
            assert difference == (caller == private)
            divergent += difference
    print(f"64 caller/private alpha renamings: invariant=64 naive captures={divergent}")

    errors = [
        ("(macro (x p p) p 1)", "duplicate"), ("(let ((x 0)(x 1)) 2)", "duplicate"),
        ("(macro (m x) x (m))", "arity"), ("(macro (m) (m) (m))", "unbound-macro"),
        ("(let ((x 1)(y x)) y)", "unbound"), ("(macro (m x) (let ((x 2)) x) 0)", "parameter-position"),
        ("(macro (m x) (x 0) 1)", "parameter-position"), ("(macro (m) (macro (q) 0 1) 0)", "syntax"),
        ("(let (1) 1)", "syntax"), ("()", "syntax"), ("1 2", "syntax"), ("(", "syntax"),
        ("(* " + "9"*120 + " " + "9"*120 + ")", "integer-limit"),
        ("(" * 81 + "0" + ")" * 81, "depth"), ("1" * 65537, "source-limit")
    ]
    for source, code in errors:
        assert run(source)["error"]["code"] == code, (source, run(source))
    # A caller-local macro enclosed inside an argument must survive a template hop.
    source = "(macro (id e) e (macro (local) 17 (id (local))))"
    assert run(source)["value"] == 17
    # A binder nested within an actual expression shadows in that expression.
    source = "(macro (twice x) (+ x x) (let ((n 2)) (twice (let ((n (+ n 1))) n))))"
    assert run(source)["value"] == 6
    depth = "(macro (d x) (+ x x) " + "(d " * 20 + "1" + ")" * 20 + ")"
    assert run(depth, budget=50)["error"]["code"] == "budget"
    source = "(let ((x 4)) (let ((x 2) (y x)) (- y x)))"
    assert run(source)["value"] == 2
    print("PASS: two fresh identities, definition-site macro lookup, nested parameter trail,")
    print("      independent control error, parallel let, 15 diagnostics, expansion budget.")


if __name__ == "__main__":
    verify()
