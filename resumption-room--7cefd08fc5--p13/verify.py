"""Independent hand reductions, a pure direct evaluator, and public CLI checks."""
import json
import random
import subprocess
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


if __name__ == "__main__":
    main()
