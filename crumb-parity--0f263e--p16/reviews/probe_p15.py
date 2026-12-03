"""Black-box review of the exact geometric allocation; no project imports."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

CLI = Path(__file__).resolve().parents[1] / "cake.py"
PEOPLE = "ABC"


def cli(*args, code=0):
    p = subprocess.run([sys.executable, "-B", str(CLI), *map(str, args)], capture_output=True,
                       text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert p.returncode == code, (p.returncode, p.stdout, p.stderr)
    return p.stdout if code == 0 else p.stderr


def independent_values(x, cert):
    bounds = list(map(F, x["bounds"]))
    trays = {p: [tuple(map(F, piece["span"])) for piece in pieces] for p, pieces in cert["allocation"].items()}
    cuts = sorted({*bounds, *(a for pieces in trays.values() for span in pieces for a in span)})
    assert cuts[0] == 0 and cuts[-1] == 1
    matrix = {p: {q: F(0) for q in PEOPLE} for p in PEOPLE}
    for a, b in zip(cuts, cuts[1:]):
        owning = [q for q in PEOPLE for left, right in trays[q] if left <= a and b <= right]
        assert len(owning) == 1, (a, b, owning)
        i = next(i for i, (l, r) in enumerate(zip(bounds, bounds[1:])) if l <= a and b <= r)
        for p in PEOPLE:
            matrix[p][owning[0]] += (b-a) * F(x["density"][p][i])
    for p, q in product(PEOPLE, repeat=2):
        assert matrix[p][q] == F(cert["values"][p][q])
        assert matrix[p][p] >= matrix[p][q]


def profile(b, c, a=(1,1,1)):
    return {"bounds": [0,"1/3","2/3",1], "density": dict(A=a, B=b, C=c),
            "tie_order": {p: {"main":[2,3,1], "tail":[3,2,1]} for p in PEOPLE}}


def run():
    with TemporaryDirectory() as td:
        source, proof = Path(td)/"input.json", Path(td)/"output.json"
        count = 0

        def divide(x):
            nonlocal count
            source.write_text(json.dumps(x))
            cli("divide",source,"-o",proof)
            cert = json.loads(proof.read_text())
            cli("verify",source,proof)
            independent_values(x, cert)
            count += 1
            return cert

        # Ties, all-zero mass, two different trimmings holders, an empty retained main.
        for x, holder in [(profile([5,5,0],[0,3,1]),None), (profile([0]*3,[0]*3,[0]*3),None),
                          (profile([7,2,1],[8,0,0]),"C"), (profile([7,2,1],[0,7,0]),"B"),
                          (profile([7,0,0],[0,0,0]),"B")]:
            s = divide(x)
            e = s["events"]
            if holder:
                other = "B" if holder == "C" else "C"
                assert [event["actor"] for event in e[5:]] == [other,holder,"A",other]
                assert sum(len(v) for v in s["allocation"].values()) == 6
            else:
                assert e[1]["piece"] is None and len(e) == 5
        zeros = [r for pieces in s["allocation"].values() for r in pieces if r["span"][0] == r["span"][1]]
        assert len(zeros) == 1
        print("five fresh profiles; empty logical piece:", zeros)

        source_profile = profile(["18/7","4/3",0],[0,"13/5","1/9"],["2/9","7/4","1/3"])
        base = divide(source_profile)
        scaled = deepcopy(source_profile)
        scales = {"A": F(3,11), "B": F(29,7), "C": F(5,17)}
        for p in PEOPLE:
            scaled["density"][p] = [str(F(v)*scales[p]) for v in source_profile["density"][p]]
        other = divide(scaled)
        assert other["allocation"] == base["allocation"]
        for p, q in product(PEOPLE, repeat=2):
            assert F(other["values"][p][q]) == F(base["values"][p][q])*scales[p]

        refined = deepcopy(source_profile)
        refined["bounds"].insert(1,"1/11")
        for p in PEOPLE:
            refined["density"][p].insert(1, refined["density"][p][0])
        alt = divide(refined)
        assert alt["events"] == base["events"] and alt["values"] == base["values"]
        assert alt["allocation"] == base["allocation"]
        tampered = deepcopy(alt)
        tampered["events"][-1]["actor"] = "other"
        proof.write_text(json.dumps(tampered))
        cli("verify",source,proof,code=2)
        cli("replay",source,proof,"--step","1",code=2)
        proof.write_text(json.dumps(base))
        assert "does not match" in cli("verify",source,proof,code=2)
        print("positive per-person scaling and redundant cut invariance; 8 profiles and 72 matrix entries checked")
        print("wrong tail actor rejected by verify and replay; equivalent refined profile has a distinct fingerprint")

        source.write_text(json.dumps(profile([5,5,0],[0,3,1])))
        cli("divide",source,"-o",proof)
        line = cli("replay",source,proof,"--step","2").strip()
        print("replay of tied trim:", line)
        assert "M1" in line and "M2" in line
        assert "5/3" not in line  # Reproducible as of V1.
        return count


if __name__ == "__main__":
    assert run() == 8
