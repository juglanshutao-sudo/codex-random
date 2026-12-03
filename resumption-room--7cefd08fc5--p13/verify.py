"""Independent hand reductions, a pure direct evaluator, and public CLI checks."""
import json
import random
import subprocess
import tempfile
import sys
from pathlib import Path

from room import execute

ROOT = Path(__file__).resolve().parent


def sample(s):
    return json.loads((ROOT / "examples" / (s + ".json")).read_text())


def var(x):
    return {"var": x}


def handle(body, ops, ret=None):
    return {"handle": body, "ops": ops, "return": ["r", var("r") if ret is None else ret]}


def pure(t, env):
    if type(t) is int:
        return t
    if "add" in t:
        return sum(pure(y, env) for y in t["add"])
    if "var" in t:
        return env[t["var"]]
    name, rhs, body = t["let"]
    return pure(body, {**env, name: pure(rhs, env)})


def generate(rng, depth, names):
    if depth == 0 or rng.randrange(3) == 0:
        if names and rng.randrange(2):
            return var(rng.choice(names))
        return rng.randrange(-9, 10)
    if rng.randrange(2):
        return {"add": [generate(rng, depth-1, names) for _ in range(2)]}
    name = rng.choice(["x", "y", "z"])
    return {"let": [name, generate(rng, depth-1, names), generate(rng, depth-1, names+[name])]}


def check_input_contract():
    ceiling = 1024 * 1024
    tests = [
        ("duplicate top-level member", (ROOT / "examples/duplicate.json").read_bytes(), "duplicate JSON member"),
        ("duplicate nested member", b'{"add":[1,{"var":"x","var":"y"}]}', "duplicate JSON member"),
        ("duplicate escaped name", br'{"add":[1,1],"\u0061dd":[2,2]}', "duplicate JSON member"),
        ("trailing data", b"17 19", "Extra data"),
        ("invalid encoding", bytes([255]), "decode"),
        ("nonstandard number", b"NaN", "invalid JSON number"),
        ("one byte over limit", b"7"+b" "*ceiling, "input exceeds 1 MiB"),
        ("exactly at limit", b"7"+b" "*(ceiling-1), None),
        ("independent object members", b'{"add":[{"add":[1,2]},{"add":[3,4]}]}', None),
    ]
    with tempfile.TemporaryDirectory() as directory:
        filename = Path(directory) / "example.json"
        for label, data, error in tests:
            filename.write_bytes(data)
            for script, flags in [("room.py",["--json"]), ("compare.py",["--file"])]:
                command = [sys.executable, "-B", str(ROOT/script), *flags, str(filename)]
                proc = subprocess.run(command, text=True, capture_output=True)
                assert proc.returncode == int(error is not None), (label, command, proc)
                if script == "room.py":
                    report = json.loads(proc.stdout)
                    if error:
                        assert report["error"]["kind"] == "input" and error in report["error"]["message"]
                    else:
                        assert report["ok"] and report["value"] == (7 if label == "exactly at limit" else 10)
                elif error:
                    assert error in proc.stderr and "agree" not in proc.stdout
                else:
                    assert "agree:" in proc.stdout
    print(f"{len(tests)} file-boundary cases passed for both public CLIs")


def check_long_replay():
    compare = [sys.executable, "-B", str(ROOT/"compare.py")]
    seed = ["--seed", "455191"]
    src = subprocess.check_output([*compare, *seed, "--case", "329"])
    run = subprocess.run([*compare, "--file", "-"], input=src, capture_output=True, check=True)
    assert b"('value', -71936), 10840 matching semantic events" in run.stdout
    vm = execute(json.loads(src), 100000)
    assert vm["steps"] == 29438 and vm["value"] == -71936 and len(vm["events"]) == 10840
    print("seed 455191 / index 329: VM and request tree agree on -71936 and 10840 events")
    run = subprocess.run([*compare, *seed, "--count", "8", "--tree-steps", "100"],
                         capture_output=True, text=True)
    assert run.returncode == 1 and "compared=6 mismatches=0 attempted=8 uncompared=2" in run.stdout
    for i in (4,5):
        assert f"not compared: seed=455191 index={i} tree_steps=100" in run.stderr
    print("tree budget 100: indices 4 and 5 unverified, cases 6 and 7 still checked; exit 1")


def main():
    for s, expected, replies in [
        ("forward", 2225, [1112, 1113]), ("once", 15, [15]),
        ("discard", 7, []), ("deep", 6, [6, 6]),
    ]:
        out = execute(sample(s))
        assert out["ok"] and out["value"] == expected, (s, out)
        assert [e["value"] for e in out["events"] if e["event"] == "reply"] == replies
        print(f"{s}: {expected}, replies {replies}")
    rec = execute(sample("forward"))["events"][0]
    assert [(f["tag"], f["source"]) for f in rec["frames"]] == [
        ("sum", "/handle/handle"), ("handler", "/handle"), ("handler", "")]
    # Same operation in the inner clause body must reach the outer handler.
    ask = {"perform": ["ask", 0]}
    inner = handle(ask, {"ask": ["p", "k", ask]})
    out = execute(handle(inner, {"ask": ["p", "k", 87]}))
    assert out["value"] == 87 and [e["handler"] for e in out["events"]] == ["/handle", ""]
    # Handler clauses close over installation env; replayed body has its own x.
    resume = {"resume": ["k", var("x")]}
    body = {"let": ["x", 100, {"add": [ask, var("x")]}]}
    out = execute({"let": ["x", 7, handle(body, {"ask": ["p", "k", resume]})]})
    assert out["value"] == 107
    print("nearest match, clause scope, lexical shadowing, frame order: pass")
    for expr, code, p in [
        (sample("unhandled"), "unhandled", "/let/2/add/1"),
        ({"var": "x"}, "unbound", ""),
        ({"let": ["k", 4, {"resume":["k",1]}]}, "type", "/let/2"),
        (handle(ask, {"ask":["p","k",var("k")]}), "type", "/ops/ask/2"),
        ({"add": [1, False]}, "syntax", "/add/1"),
        (handle(0, {"unused":["p","p",0]}), "syntax", "/ops/unused/1"),
    ]:
        error = execute(expr)["error"]
        assert (error["kind"], error["path"]) == (code, p)
    replayed = execute(sample("replayed-reply"))
    assert replayed["value"] == 23 and replayed["steps"] == 52
    replies = [(e["call"], e["value"], e["enclosing_calls"]) for e in replayed["events"]
               if e["event"] == "reply"]
    assert replies == [(1, 11, [2]), (2, 11, []), (1, 12, [3]), (3, 12, [])]
    for op, escaped in [("bad/name", "bad~1name"), ("x~/y", "x~0~1y"), ("", "")]:
        err = execute(handle(0, {op:["p","k",0]}))["error"]
        assert err["path"] == "/ops/" + escaped and err["kind"] == "syntax"
    print("replayed reply: call 1 returns 11 inside call 2, 12 inside call 3; total 23")
    print("invalid operation keys: slash, tilde and empty JSON Pointer tokens verified")
    steps = execute(sample("forward"))["steps"]
    assert execute(sample("forward"), steps)["value"] == 2225
    assert execute(sample("forward"), steps-1)["error"]["kind"] == "budget"
    print("six located faults and exact budget boundary: pass")
    rng = random.Random(27631)
    for _ in range(256):
        t = generate(rng, 5, [])
        assert execute(t)["value"] == pure(t, {}), t
    print("256 pure comparisons against recursive evaluator: pass (seed 27631)")
    for data, flags, status, expected in [
        ('{"add":[2,3]}', [], 0, "result  5"),
        ('{"add":[1,2],"add":[3,4]}', ["--json"], 1, "duplicate JSON member"),
        ("{", ["--json"], 1, '"kind": "input"'),
        ("2", ["--steps","0"], 2, "must be positive"),
    ]:
        cmd = [sys.executable, str(ROOT/"room.py"), "-", *flags]
        p = subprocess.run(cmd, input=data, text=True, capture_output=True)
        assert p.returncode == status and expected in p.stdout+p.stderr, (cmd, p)
    print("four CLI stdin/JSON/exit assertions: pass")
    check_input_contract()
    check_long_replay()


if __name__ == "__main__":
    main()
