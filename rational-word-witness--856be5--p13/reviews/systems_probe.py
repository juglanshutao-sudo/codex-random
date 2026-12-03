"""Independent public-CLI probes by /root/systems_panel. Optional project-root argument."""
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile


root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
cmd = [sys.executable, "-B", str(root / "rww.py")]


def invoke(*args):
    run = subprocess.run([*cmd, *map(str, args)], capture_output=True, check=False)
    return run.returncode, json.loads(run.stdout)


def path_sum(m, word):
    total = Fraction(0)
    for path in product(range(len(m["initial"])), repeat=len(word) + 1):
        w = Fraction(m["initial"][path[0]]) * Fraction(m["final"][path[-1]])
        for pos, symbol in enumerate(word):
            w *= Fraction(m["transitions"][symbol][path[pos]][path[pos + 1]])
        total += w
    return total


def delay_machine(n, alphabet):
    return {"initial": [1] + [0] * (n-1), "final": [0] * (n-1) + [1],
            "transitions": {s: [[int(j == i+1) for j in range(n)] for i in range(n)] for s in alphabet}}


with tempfile.TemporaryDirectory() as directory:
    d = Path(directory)
    pair, proof = d / "model.json", d / "proof.json"
    alphabet = ["月", "A"]
    left = delay_machine(3, alphabet)
    left["transitions"]["月"][0][1] = "-1/3"
    right = {"initial": [1], "final": [0], "transitions": {s: [[1]] for s in alphabet}}
    model = dict(alphabet=alphabet, left=left, right=right)
    pair.write_text(json.dumps(model))
    all_words = [list(w) for k in range(4) for w in product(alphabet, repeat=k)]
    expected = next(w for w in all_words if path_sum(left,w) != path_sum(right,w))
    ret, witness = invoke("compare", pair)
    proof.write_text(json.dumps(witness))
    verified = invoke("verify", pair, proof)
    print("ordered witness", expected, witness["word"], witness["evaluation"]["difference"], ret, verified)
    assert witness["word"] == expected and verified[0] == 0
    for word in all_words:
        assert Fraction(invoke("evaluate", pair, json.dumps(word))[1]["difference"]) == path_sum(left,word)-path_sum(right,word)
    print("exact path-sum comparison", len(all_words), "words")
    later = expected[:-1] + ["A"]
    evaluated = invoke("evaluate", pair, json.dumps(later))[1]
    witness.update(word=later,evaluation={k:v for k,v in evaluated.items() if k not in ("word","status")})
    proof.write_text(json.dumps(witness))
    print("later valid difference rejected", invoke("verify", pair, proof))
    model["right"] = left
    pair.write_text(json.dumps(model))
    closure = invoke("compare", pair)[1]
    proof.write_text(json.dumps(closure))
    print("closure reopened",invoke("verify",pair,proof),"work=1",invoke("compare",pair,"--work","1"))
    closure["closure"]["月"][0][0] = "99"
    proof.write_text(json.dumps(closure))
    print("tampered closure",invoke("verify",pair,proof))
    right = {"initial":[0],"final":[1],"transitions":{"t":[[2**480]]}}
    pair.write_text(json.dumps(dict(alphabet=["t"],left=delay_machine(8,["t"]),right=right)))
    generated = subprocess.run([*cmd,"compare",str(pair)],capture_output=True)
    proof.write_bytes(generated.stdout)
    j = json.loads(generated.stdout)
    print("unreachable scale",generated.returncode,j["word"],j["evaluation"]["difference"],"verify",invoke("verify",pair,proof,"--work","20000000"))
