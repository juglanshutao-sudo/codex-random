"""End-to-end file, certificate, malformed-input and long-word checks."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heaptrace import compare, verify


def cli(*args, expect=0, stdin=None):
    p = subprocess.run([sys.executable, "trace.py", *map(str, args)], cwd=ROOT,
                       input=stdin, text=True, capture_output=True)
    assert p.returncode == expect, (args, p.returncode, p.stderr)
    if expect:
        assert "trace:" in p.stderr and "Traceback" not in p.stderr
    return p.stdout if not expect else p.stderr.strip()


def exercise(tmp):
    scratch = tmp / "report.json"
    for case in ["equivalent", "conflict", "missing"]:
        source = f"examples/{case}.json"
        saved = f"examples/{case}.report.json"
        expected = json.loads((ROOT / saved).read_text())
        cli("compare", source, "-o", scratch)
        assert json.loads(scratch.read_text()) == expected
        assert json.loads(cli("verify", source, scratch)) == {"verified": True, "equivalent": case == "equivalent"}
        if case == "equivalent":
            print("walk (all steps)")
            print(cli("walk", source, scratch).strip())
            truncated = [json.loads(line) for line in cli("walk", source, scratch, "--limit", 1).splitlines()]
            assert truncated[-1] == {"shown": 1, "total": 2, "complete": False}
        else:
            print(case, json.dumps(expected["proof"], ensure_ascii=False))
            cli("walk", source, scratch, expect=2)
    sage = json.loads(cli("normal", "examples/sage.json", "--side", "right"))
    assert sage == [["b"], ["a", "d"], ["a"], ["b", "c"]]
    print("Sage fixture", sage)

    empty = {"independent": [], "left": [], "right": []}
    corpus = [
        empty,
        {"independent": [], "left": ["a", "b"], "right": ["b", "a"]},
        {"independent": [["你 好", "ß"], ["ß", "你 好"]], "left": ["ß", "你 好"], "right": ["你 好", "ß"]},
    ]
    for case in corpus:
        raw = json.dumps(case)
        cli("compare", "-", "-o", scratch, stdin=raw)
        cli("verify", "-", scratch, stdin=raw)
    invalid = ['{"independent":[],"left":[],"left":[],"right":[]}', '{"left":', '[]',
               json.dumps({**empty, "independent": [["a", "a"]]}),
               json.dumps({**empty, "left": "ab"}), json.dumps({**empty, "right": [""]})]
    for raw in invalid:
        cli("compare", "-", expect=2, stdin=raw)
    source = tmp / "case.json"
    source.write_text(json.dumps(empty))
    assert "replace input case" in cli("compare", source, "-o", source, expect=2)
    assert json.loads(source.read_text()) == empty
    print("input contract: empty, no/full independence, Unicode tokens, repeated reverse pairs, bad JSON and self-pairs passed")

    case = "examples/equivalent.json"
    report = json.loads((ROOT / "examples/equivalent.report.json").read_text())
    broken = []
    for key, val in [("moves", [[20, 0]]), ("moves", []), ("moves", [[True, 0]]),
                     ("moves", [[3, 1], [2, 1]]), ("adjacent_swaps", False)]:
        bad = deepcopy(report)
        bad["proof"][key] = val
        broken.append((case, bad))
    bad = deepcopy(report)
    bad["left_layers"] = []
    broken.append((case, bad))
    case = "examples/conflict.json"
    conflict = json.loads((ROOT / "examples/conflict.report.json").read_text())
    for key, val in [("first_difference", 100), ("right", []), ("letters", ["read:amber", "read:blue"])]:
        bad = deepcopy(conflict)
        bad["proof"][key] = val
        broken.append((case, bad))
    # A move can reach the target and still be an illegal swap.
    dependent = {"left": ["lock", "write"], "right": ["write", "lock"], "independent": []}
    source.write_text(json.dumps(dependent))
    forged = json.loads(cli("compare", source))
    forged.update(equivalent=True, proof={"kind": "swaps", "moves": [[1, 0]], "adjacent_swaps": 1})
    broken.append((source, forged))
    for filename, bad in broken:
        error = cli("verify", filename, "-", expect=2, stdin=json.dumps(bad))
    print(f"tampered reports rejected={len(broken)}; final case: {error}")


def long_word():
    n = 12000
    relation = {"a": {"b"}, "b": {"a"}}
    a, b = ["a"] * n, ["b"] * n
    left, right = a + b, b + a
    result = compare(left, right, relation)
    verify(left, right, relation, result)
    proof = result["proof"]
    assert proof["adjacent_swaps"] == n*n and len(proof["moves"]) == n
    assert len(result["left_layers"]) == n and all(x == ["a", "b"] for x in result["left_layers"])
    print(f"long word: {len(left)} tokens/side, {len(proof['moves'])} moves, {n*n} legal adjacent swaps verified")
    alphabet = [str(i) for i in range(n)]
    result = compare(alphabet, list(reversed(alphabet)), {a: set() for a in alphabet})
    assert not result["equivalent"] and len(result["proof"]["letters"]) == 2
    print(f"large alphabet: {n} distinct dependent events, reversed, two-letter projection found")


if __name__ == "__main__":
    with TemporaryDirectory(dir=ROOT) as directory:
        exercise(Path(directory))
    long_word()
    print("PASS")
