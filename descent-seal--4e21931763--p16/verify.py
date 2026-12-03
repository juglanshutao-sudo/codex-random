"""Executable V1 regression and small exhaustive composition checks."""
from copy import deepcopy
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
from closure import analyze, multiply
from language import evaluate, program, read_json
from replay import joined, verify

BASE = Path(__file__).resolve().parent


def cli(*args, code=0):
    result = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=BASE, capture_output=True, text=True)
    if result.returncode != code:
        raise AssertionError((args, result.returncode, result.stdout, result.stderr))
    return result.stdout + result.stderr


def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("accepted invalid input")


def run():
    matrices = [("".join(x[:2]), "".join(x[2:])) for x in product(".=<", repeat=4)]
    def graph(rows):
        return "f", "f", frozenset((r, c, ch == "<") for r, row in enumerate(rows)
                                   for c, ch in enumerate(row) if ch != ".")
    for a, b in product(matrices, repeat=2):
        assert graph(multiply(a, b, 2)) == joined(graph(a), graph(b))
    print("6561 pairs of complete 2x2 three-valued matrices agree (sparse vs dense)")
    for name, status in [("relay", "proved"), ("arity", "proved"), ("stuck", "unproved"),
                         ("lost", "unproved"), ("zero-arity", "unproved")]:
        source = program(BASE / f"examples/{name}.json")
        cert = analyze(source, 200)
        assert cert["status"] == status
        print(name, verify(source, cert))
    source = program(BASE / "examples/relay.json")
    cert = analyze(source, 5)
    assert (cert["status"], len(cert["nodes"]), len(cert["loops"])) == ("proved", 5, 2)
    assert analyze(source, 4)["status"] == "budget"
    legacy = read_json(BASE / "evidence/relay.cert.json")
    assert legacy["schema"] == "descent-seal/1"
    assert {**cert, "schema": legacy["schema"]} == legacy
    verify(source, legacy)
    for n, tag in product(range(10), repeat=2):
        assert evaluate(source, "left", [n, tag], 2*n) == {"status":"returned","value":tag,"calls":2*n}
    print("100 concrete relay inputs match return value and exact tail-call count")
    for corrupt in ["unicode-matrix", "missing-node", "missing-loop", "fake-parent", "source", "witness", "fake-index", "false-proof"]:
        c = deepcopy(cert)
        if corrupt == "unicode-matrix": c["nodes"][0]["matrix"][0] = ".="
        if corrupt == "missing-node": c["nodes"].pop()
        if corrupt == "missing-loop": c["loops"].pop()
        if corrupt == "fake-parent": c["nodes"][2]["prefix"] = 4
        if corrupt == "source": c["source_sha256"] = ""
        if corrupt == "witness": c["witness"] = 0
        if corrupt == "fake-index": c["loops"][0]["strict"] = [False]
        if corrupt == "false-proof":
            src = program(BASE / "examples/stuck.json")
            c = analyze(src, 2)
            c["status"], c["loops"][0]["strict"], c["witness"] = "proved", [0], None
            rejects(verify, src, c)
            continue
        rejects(verify, source, c)
    print("8 altered proof fields or omitted graphs rejected")
    with TemporaryDirectory(dir=BASE) as tmp:
        archive = Path(tmp) / "cert.json"
        cli("seal.py", "check", "examples/relay.json", "--budget", "4", "--save", archive, code=3)
        cli("replay.py", "examples/relay.json", archive, code=2)
        cli("seal.py", "check", "examples/relay.json", "--budget", "5", "--save", archive)
        cli("replay.py", "examples/relay.json", archive)
        assert "remaining" in cli("seal.py", "explain", "examples/relay.json", archive, "2")
        cli("seal.py", "explain", "examples/relay.json", archive, "5", code=2)
        cli("seal.py", "check", "examples/unsafe-pred.json", code=2)
        cli("seal.py", "check", "examples/stuck.json", "--save", archive, code=1)
        cli("replay.py", "examples/stuck.json", archive)
        cli("seal.py", "run", "examples/stuck.json", "stay", "4", "--fuel", "4", code=3)
        cli("seal.py", "run", "examples/relay.json", "left", "-1", "5", code=2)
        assert json.loads(cli("seal.py", "run", "examples/lost.json", "once", "0"))["value"] == 7
        bad = Path(tmp) / "bad.json"
        bad.write_text('{"functions":{},"functions":{}}')
        assert "duplicate key" in cli("seal.py", "check", bad, code=2)
        for expr in [{"pred":[]}, -1, False]:
            obj = {"functions":{"unit":{"params":[],"body":{"return":expr}}}}
            bad.write_text(json.dumps(obj))
            cli("seal.py","check",bad,code=2)
        for name, body, args, status in [
            ("constant", {"return":0}, [], "proved"),
            ("constant-loop", {"call":"f","args":[]}, [], "unproved"),
            ("mixed", {"if0":"x","zero":{"call":"f","args":["x"]},
                       "positive":{"call":"f","args":[{"pred":"x"}]}}, ["x"], "unproved")]:
            obj = {"functions":{"f":{"params":args,"body":body}}}
            bad.write_text(json.dumps(obj))
            cli("seal.py", "check", bad, "--save", archive, code=0 if status == "proved" else 1)
            assert status in cli("replay.py", bad, archive)
    print("CLI: refused budget report, retried, reopened, explained; rejected malformed source, unsafe pred, wrong entry data; zero arity and mixed branch handled")


if __name__ == "__main__":
    run()
