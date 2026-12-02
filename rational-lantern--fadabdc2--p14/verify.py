"""Offline acceptance: compare to a denominator scan, test large cases, replay files and CLI."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import subprocess
import sys

from certificate import read_document, verify
from intervals import Interval, parse_interval
from solver import solve
from check_layers import exercise as check_second_layers

ROOT = Path(__file__).resolve().parent


def require(condition, context):
    if not condition:
        raise AssertionError(context)


def brute(interval):
    """Enumerate every possible numerator for successive q using only comparisons."""
    lo, hi = interval.low, interval.high
    if lo == hi and not (interval.left_closed and interval.right_closed):
        return None
    for q in range(1, lo.denominator + hi.denominator + 1):
        winners = []
        for p in range((lo*q).__floor__(), (hi*q).__ceil__() + 1):
            x = F(p, q)
            lower = x >= lo if interval.left_closed else x > lo
            upper = x <= hi if interval.right_closed else x < hi
            if lower and upper:
                winners.append(p)
        if winners:
            w = min(winners, key=abs)
            return {"witness": str(F(w, q)), "denominator": str(q),
                    "numerators": [str(winners[0]), str(winners[-1])]}
    raise AssertionError(str(interval))


def grid():
    pts = sorted({F(p, q) for q in range(1, 8) for p in range(-2*q, 2*q + 1)})
    count = 0
    for (lo, hi), (lc, rc) in product(combinations_with_replacement(pts, 2), product((False, True), repeat=2)):
        window = Interval(lo, hi, lc, rc)
        doc = solve(window)
        verify(window, doc)
        require(doc["result"] == brute(window), str(window))
        count += 1
    print(f"Exhaustive signed grid: {len(pts)} endpoints, {count} intervals, all minimizers match enumeration.")


def extremes():
    n = 10**200
    window = parse_interval(f"(0,1/{n})")
    doc = solve(window)
    require(doc["result"]["witness"] == f"1/{n+1}" and doc["runs"] == [["upper", str(n - 1)]], "long run")
    verify(window, doc)
    reflected = parse_interval(f"(-1/{n},0)")
    reflected_doc = solve(reflected)
    require(reflected_doc["result"]["witness"] == f"-1/{n+1}" and len(reflected_doc["runs"]) == 1, "reflection")
    verify(reflected, reflected_doc)
    print("Long quotient: positive and reflected open windows at 1/10^200 each use 1 run.")
    a, b = 1, 1
    for _ in range(1250):
        a, b = b, a + b
    lo, hi = sorted((F(a, b), F(b, a+b)))
    window = Interval(lo, hi, False, False)
    doc = solve(window)
    require(doc["result"]["witness"] == str(F(a+b, a+2*b)), "Fibonacci mediant")
    require(len(doc["runs"]) >= 1200, "Fibonacci chain depth")
    verify(window, doc)
    print(f"Adjacent Fibonacci endpoints: {len(doc['runs'])} alternating runs, {len(doc['result']['denominator'])}-digit denominator.")
    window = parse_interval(f"[-{n},{n}]")
    doc = solve(window)
    require(doc["result"] == {"denominator":"1","witness":"0","numerators":[str(-n),str(n)]}, "huge tie set")
    verify(window, doc)
    print("Tie range: 2×10^200+1 integer minimizers encoded by two endpoints.")


def rejected(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f"accepted invalid {label}")


def mutations():
    window = parse_interval("(1/3,1/2)")
    base = solve(window)
    cases = [
        ("proof", "lower", "1/4"), ("proof", "upper", "2/3"),
        ("result", "witness", "3/7"), ("result", "witness", "4/10"),
        ("result", "denominator", "7"), ("result", "numerators", ["2","3"]),
    ]
    for key, field, value in cases:
        doc = deepcopy(base)
        doc[key][field] = value
        rejected(lambda: verify(window, doc), field)
    for runs in ([], [["upper","1"]], [["upper","3"]], [["upper","0"]], [["lower", True]], [["side","1"]]):
        doc = dict(base, runs=runs)
        rejected(lambda: verify(window, doc), "run replay")
    rejected(lambda: verify(parse_interval("[1/3,1/2)"), base), "swapped interval")
    tie = parse_interval("[-2,3]")
    doc = solve(tie)
    doc["result"]["numerators"] = ["-2", "2"]
    rejected(lambda: verify(tie, doc), "incomplete tie range")
    empty = solve(parse_interval("(1,1)"))
    empty["interval"] = "[1,1]"
    rejected(lambda: verify(parse_interval("[1,1]"), empty), "false empty claim")
    for raw in ("[-1/0,3]", "[3,2]", "[nan,5]", "[1,2", "[1e2,200]", "[1,2,3]"):
        rejected(lambda: parse_interval(raw), raw)
    print("Rejected 15 altered certificates and 6 malformed or reversed intervals.")


def cli(*args, data=None, ok=True):
    proc = subprocess.run([sys.executable, "-B", str(ROOT / "lantern.py"), *args],
                          capture_output=True, text=True, input=data, timeout=10)
    require(proc.returncode == (0 if ok else 2), (args, proc.returncode, proc.stderr))
    return proc.stdout


def examples():
    cases = json.loads((ROOT / "evidence/cases.json").read_text())
    for row in cases:
        raw = cli("solve", row["interval"], "--json")
        result = json.loads(raw)["result"]
        require((result and result["witness"]) == row["witness"], row)
        require(cli("check", row["interval"], "-", data=raw).startswith("Verified "), row["name"])
        saved = ROOT / "evidence" / (row["name"] + ".json")
        if saved.is_file():
            with saved.open() as stream:
                require(read_document(stream) == json.loads(raw), row["name"])
            cli("check", row["interval"], str(saved))
    cli("check", "[0,1]", "-", data='{"x":1,"x":2}', ok=False)
    cli("check", "[0,1]", "-", data="", ok=False)
    cli("solve", "[1,0]", ok=False)
    trace = cli("explain", "[3.1415925,3.1415935)")
    require(trace == (ROOT / "evidence/pi-trace.txt").read_text(), "verified teaching trace")
    require("106 + 7 = 113" in trace and "last excluded 22/7" in trace, "π arithmetic")
    require("Empty interval" in cli("explain", "[1,1)"), "empty trace")
    require("All winners" in cli("explain", "[-2,2]"), "integers trace")
    print(f"{len(cases)} examples solved and checked in separate CLI processes; saved certificates agree.")


if __name__ == "__main__":
    grid()
    extremes()
    mutations()
    examples()
    check_second_layers()
    for name, window in [("second-pi", "[3.1415925,3.1415935)"), ("second-tied", "(0,1)"),
                         ("second-integers", "[-3,2.5)")]:
        saved = ROOT / "evidence" / (name + ".json")
        require(cli("next", window, "--json") == saved.read_text(), name)
        cli("check", window, str(saved))
    require("No second layer" in cli("next", "[-3/7,-3/7]"), "no runner-up in a singleton")
    require("No denominator layers" in cli("next", "[1,1)"), "no layers in an empty interval")
    print("Replayed three V3 certificates via the CLI alongside the three original V1 certificates.")
