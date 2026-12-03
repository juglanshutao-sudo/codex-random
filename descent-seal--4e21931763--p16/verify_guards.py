"""Exercise V2 at the CLI and check all emitted arcs against concrete branches."""
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from closure import analyze, generators
from language import evaluate, program, read_json
from replay import verify
from verify import BASE, cli, rejects


def main():
    source = program(BASE / "examples/reset.json")
    for filename, expected in [("reset.v1.cert.json","unproved"), ("reset.cert.json","proved")]:
        c = read_json(BASE / "evidence" / filename)
        assert c["status"] == expected
        print(filename, verify(source, c))
        c["schema"] = "descent-seal/2" if expected == "unproved" else "descent-seal/1"
        rejects(verify, source, c)
    for n in (0, 1, 2, 17, 99999):
        assert evaluate(source, "reset", [n], 1) == {"status":"returned", "value":0, "calls":int(n>0)}
    checks = 0
    with TemporaryDirectory(dir=BASE) as tmp:
        p = Path(tmp) / "branches.json"
        for x in (0, 2):
            for y in (0, 2):
                args = [0, "x", "y", 3]
                if x: args.append({"pred":"x"})
                if y: args.append({"pred":"y"})
                leaf = {"call":"out", "args":args}
                inner = {"if0":"y","zero":{"return":0},"positive":{"return":0}}
                inner["positive" if y else "zero"] = leaf
                outer = {"if0":"x","zero":{"return":0},"positive":{"return":0}}
                outer["positive" if x else "zero"] = inner
                obj = {"functions":{"f":{"params":["x","y"],"body":outer},
                                    "out":{"params":[f"p{i}" for i in range(len(args))],"body":{"return":0}}}}
                p.write_text(json.dumps(obj))
                validated = program(p)
                (_, _, _, rows), = generators(validated)
                assert (rows[0][0], rows[1][0]) == ("<" if x else "=", "<" if y else "=")
                assert rows[0][3] == rows[1][3] == "."
                verify(validated, analyze(validated, 8))
                for a,b in product(range(5), repeat=2):
                    if bool(a) != bool(x) or bool(b) != bool(y):
                        continue
                    values = [0, a, b, 3] + ([a-1] if x else []) + ([b-1] if y else [])
                    for old,row in zip((a,b), rows):
                        for new,sym in zip(values, row):
                            assert sym == "." or (new < old if sym == "<" else new <= old)
                    checks += 1
        cert = Path(tmp) / "out"
        src = "examples/reset.json"
        cli("seal.py","check",src,"--save",cert)
        assert "VERIFIED proved" in cli("replay.py",src,cert)
        for filename, expected in [("stuck","unproved"), ("lost","unproved"), ("relay","proved")]:
            c = analyze(program(BASE / f"examples/{filename}.json"), 10)
            assert c["status"] == expected
    print(f"all {checks} assignments x,y=0..4 checked against their exact branch and emitted arcs")
    print("positive-guard zero strict; zero/untested weak; 3 unknown; legacy downgrade/upgrade mismatch rejected")
    obj = {"functions":{"f":{"params":["x"],"body":{"call":"f","args":[0]}}}}
    (_, _, _, rows), = generators(obj)
    assert rows == ("=",) and analyze(obj, 2)["status"] == "unproved"


if __name__ == "__main__":
    main()
