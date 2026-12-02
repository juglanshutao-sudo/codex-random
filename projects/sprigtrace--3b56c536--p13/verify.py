#!/usr/bin/env python3
"""Offline acceptance suite. The small-input oracle keeps each generation in full."""
import cmath
import json
import math
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
import sprigtrace as compiler

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"


def run(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "sprigtrace.py"), *map(str,args)],
                          capture_output=True, text=True, timeout=10)


def oracle(seed, rules, depth, angle, heading):
    word = [(s, (("axiom", i),)) for i, s in enumerate(seed)]
    for _ in range(depth):
        fresh = []
        for s, origin in word:
            if s in rules:
                fresh.extend((c, origin + ((s,j),)) for j,c in enumerate(rules[s]))
            else:
                fresh.append((s,origin))
        word = fresh
    pos, direction = 0j, cmath.rect(1, math.radians(heading))
    turn = cmath.rect(1, math.radians(angle))
    saved, strokes = [], []
    for char, path in word:
        if char == "F":
            strokes.append((pos, pos+direction, len(saved), path))
        if char in "Ff":
            pos += direction
        elif char == "+":
            direction *= turn
        elif char == "-":
            direction /= turn
        elif char == "[":
            saved.append((pos, direction))
        elif char == "]":
            pos, direction = saved.pop()
    assert not saved
    return strokes, len(word), pos, direction


def differential():
    rng = random.Random(13117)
    cases = [
        ("F", {"F":"F+F"}, 2, 90, 0),
        ("F[+F[-F]]fF", {}, 4, 90, 0),
        ("[AF]F", {"A":"", "F":"F+F"}, 2, 90, 90),
        ("AF", {"A":"FB", "B":"BF"}, 5, 20, 0),
        ("AB", {"A":"[F", "B":"F]"}, 1, 28, 0),
    ]
    tokens = ("F","f","A","B","+","-","[+F]","[-B]","[A[-F]B]")
    for _ in range(100):
        def body():
            return "".join(rng.choices(tokens, k=rng.randrange(5)))
        seed = body() or "F"
        rules = {k:body() for k in ("A","B","F") if rng.randrange(3)}
        cases.append((seed, rules, rng.randrange(5), rng.choice([17.5,90,120,-27]), rng.choice([0,90,-33])))
    checks = 0
    paths_checked = 0
    for seed, rules, depth, angle, heading in cases:
        lines = [f"axiom {seed}", f"angle {angle}", f"heading {heading}"]
        lines += [f"rule {symbol} -> {body}" for symbol, body in rules.items()]
        source = "\n".join(lines)
        g = compiler.parse(source)
        model, terminals, pos, direction = oracle(seed, rules, depth, angle, heading)
        actual = compiler.draw(g, depth)
        assert len(actual.strokes) == len(model) and actual.terminals == terminals
        assert abs(complex(*actual.position) - pos) < 1e-8
        assert abs(cmath.rect(1, math.radians(actual.heading)) - direction) < 1e-8
        for i, (start,end,level,path) in enumerate(model):
            record = actual.strokes[i]
            assert abs(complex(*record.start)-start)<1e-8 and abs(complex(*record.end)-end)<1e-8
            assert level == record.level
            # Independently derive expected source line and character column from the fixture.
            key, offset = path[-1]
            line = 1 if key == "axiom" else 4+list(rules).index(key)
            column = (7 if key == "axiom" else 11) + offset
            assert record.site == f"{line}:{column}" and lines[line-1][column-1] == "F"
            checks += 1
        for i in sorted({1, (len(model)+1)//2, len(model)}):
            if i < 1 or i > len(model):
                continue
            trace = compiler.draw(g,depth,stroke=i).trace
            path = model[i-1][3]
            assert [(h["production"],h["offset"]) for h in trace] == list(path)
            for generation, hop in enumerate(trace):
                assert hop["generation"] == generation
                assert lines[hop["line"]-1][hop["column"]-1] == hop["symbol"]
            paths_checked += 1
    return dict(cases=len(cases), endpoints_and_sites=checks, queried_paths=paths_checked, seed=13117)


def fixtures(tmp):
    results = {}
    for name, depth, queried in [('fen-plume',4,128),('fork',0,3),('wind-comb',6,None)]:
        spec = EXAMPLES / (name + ".sprig")
        svg = tmp / (name + ".svg")
        args = [spec, "-d", depth, "-o", svg]
        if queried:
            args += ["--stroke",queried]
        first = run(*args)
        assert first.returncode == 0, first.stderr
        expected = json.loads((EXAMPLES / (name+".json")).read_text())
        assert json.loads(first.stdout) == expected
        data = svg.read_bytes()
        second = run(*args)
        assert second.returncode == 0 and first.stdout == second.stdout
        assert data == svg.read_bytes() == (EXAMPLES / (name+".svg")).read_bytes()
        records = ET.fromstring(data).findall(".//{http://www.w3.org/2000/svg}polyline")
        assert len(records) == expected["strokes"]
        assert [r.get("id") for r in records] == [f"stroke-{i+1}" for i in range(len(records))]
        results[name] = len(records)
    fork = json.loads(run(EXAMPLES/"fork.sprig", "-d", 0, "--stroke", 3).stdout)
    assert fork["selection"]["start"] == [1,0] and fork["selection"]["end"] == [2,0]
    square = json.loads(run(EXAMPLES/"square.sprig","-d",2).stdout)
    assert square["strokes"] == 4 and math.hypot(*square["final_position"]) < 1e-8
    return results


def failures(tmp):
    cases = [
        ("axiom ]F", [], "1:7: closing bracket"),
        ("axiom X\n rule X -> [F", [], "2:12: unclosed"),
        ("axiom A\nrule A -> F\nrule A -> F", [], "3:6: duplicate"),
        ("axiom F\nangle 90\nangle 10", [], "3:1: duplicate"),
        ("axiom F\nturn 30", [], "2:1: invalid directive"),
        ("axiom F?F", [], "1:8: unsupported"),
        ("axiom F\nstep nan", [], "2:6: step must"),
        ("axiom F\nangle inf", [], "2:7: angle must"),
        ("axiom F\nrule F -> FF", ["-d","64"], "exceeds 100000 final"),
        ("axiom "+"A"*20_000+"\nrule A -> A", ["-d","64"], "exceeds 1000000 symbol visits"),
        ("axiom F", ["--stroke","0"], "start at 1"),
        ("axiom X", ["--stroke","1"], "outside drawing"),
        ("axiom F", ["-d","65"], "depth must"),
        ("axiom F", ["--limit","150001"], "limit must"),
        ("axiom F"+"F"*65536, [], "exceeds 65536 bytes"),
        (b"axiom \xff", [], "decode"),
    ]
    src, out = tmp/"test.sprig", tmp/"test.svg"
    for value, options, expected in cases:
        src.write_bytes(value if isinstance(value,bytes) else value.encode())
        out.unlink(missing_ok=True)
        for old in (False,True):
            if old:
                out.write_bytes(b"prior valid drawing")
            bad = run(src, "-d", 1, "-o", out, *options)
            assert bad.returncode == 2 and expected in bad.stderr and not bad.stdout, (expected, bad)
            assert out.read_bytes() == b"prior valid drawing" if old else not out.exists()
    src.write_text("axiom F")
    assert run(src, "-d", 0, "-o", src).returncode == 2 and src.read_text()=="axiom F"
    return len(cases)*2+1


def main():
    result = {"oracle": differential()}
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        result["stable_svg_strokes"] = fixtures(tmp)
        result["publication_error_checks"] = failures(tmp)
    probe = subprocess.check_output([sys.executable, str(ROOT/"probes/v0.py")])
    assert probe == (ROOT/"evidence/v0.json").read_bytes()
    png = (ROOT/"evidence/fen-plume.png").read_bytes()
    assert png[:8] == bytes.fromhex("89504e470d0a1a0a")
    assert struct.unpack(">II", png[16:24]) == (800,700)
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
