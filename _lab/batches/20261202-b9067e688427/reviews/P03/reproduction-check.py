"""Run from a copy of the study; compare public output to analytic Bernoulli results."""
import json
import subprocess
import sys
import tempfile
from decimal import Decimal as D, localcontext
from pathlib import Path


with tempfile.TemporaryDirectory() as td, localcontext() as context:
    context.prec = 100
    path = Path(td, "bernoulli.json")
    def run(kind, p1, founders, generation):
        path.write_text(json.dumps({"laws":[{"name":"B", "probabilities":[str(1-p1), str(p1)]}]}))
        flag = "--generations" if kind == "compare" else "--generation"
        return subprocess.run([sys.executable, "lineage.py", kind, str(path),
            "--founders", str(founders), flag, str(generation), *(["--format", "json"]
            if kind == "compare" else [])], capture_output=True, text=True)
    # A Bernoulli lineage either dies or leaves exactly one child.
    # Its survival through t generations is s**t, independently of other founders.
    s = D(".999")
    result = run("compare", s, 64, 2000)
    result.check_returncode()
    rows = json.loads(result.stdout)["laws"]["B"]["rows"]
    for row in rows:
        t = row["t"]
        extinct = (1-s**t)**64
        old = (1-s**(t-1))**64 if t else D(0)
        for key, expected in [("by", extinct), ("new", extinct-old), ("later", 1-extinct),
                              ("expected", 64*s**t)]:
            delta = abs(D(row[key])-expected)
            assert delta <= max(abs(expected)*D("5.1e-18"), D("1e-93")), (key,t,delta)
    print("Bernoulli closed form matched in all 2001 rows at 64 founders; generation 2000:")
    print({k:rows[-1][k] for k in ("by", "new", "later", "expected")})
    s = D(".876543210989")
    result = run("distribution", s, 64, 8)
    print("bounded Bernoulli distribution exit", result.returncode)
    if result.returncode:
        print(result.stderr.strip())
    else:
        expected_num = 876543210989 ** 512
        expected_den = 10 ** 6144
        # Read large integers in short chunks to avoid interpreter input-digit settings.
        def read_integer(text):
            value = 0
            for i in range(0, len(text), 8):
                chunk = text[i:i+8]
                value = value*10**len(chunk) + int(chunk)
            return value
        probability = json.loads(result.stdout)["distributions"]["B"]["64"]
        n, d = map(read_integer, probability.split("/"))
        assert (n, d) == (expected_num, expected_den)
        print("all-64 survival mass equals (876543210989 / 10^12)^512")
