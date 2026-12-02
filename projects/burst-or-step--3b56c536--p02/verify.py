"""Run independent correctness checks and reproduce the stored study."""
import csv
import itertools
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from burst import ROOT, compare
from segment import fit, match


def exhaustive(y, levels, penalty, m, cap):
    """Enumerate all cut masks; price each slice directly against every level."""
    optimum = None
    for mask in range(1 << (len(y)-1)):
        cuts = tuple(i+1 for i in range(len(y)-1) if mask >> i & 1)
        ends = (0, *cuts, len(y))
        if min(b-a for a,b in zip(ends, ends[1:])) < m:
            continue
        total = penalty * len(cuts)
        for a,b in zip(ends, ends[1:]):
            costs = [[(v-level)**2 for v in y[a:b]] for level in levels]
            total += min(sum(min(c,cap) if cap is not None else c for c in losses) for losses in costs)
        result = (total, len(cuts))
        optimum = result if optimum is None else min(optimum, result)
    return optimum


def check_fitter():
    rng = random.Random(1515)
    count = 0
    for n in range(1, 10):
        for _ in range(24):
            y = [rng.randrange(-6,7)/2 for _ in range(n)]
            levels = [-2,0,3]
            m = rng.randint(1,n)
            penalty = rng.randrange(6)/2
            for cap in (None, 2.25):
                out = fit(y, levels, penalty, m, cap)
                assert (out["objective"], len(out["cuts"])) == exhaustive(y, levels, penalty, m, cap)
                segments = out["segments"]
                assert segments[0]["start"] == 0 and segments[-1]["stop"] == n
                assert all(a["stop"] == b["start"] for a,b in zip(segments,segments[1:]))
                losses = [(x-s["level"])**2 for s in segments for x in y[s["start"]:s["stop"]]]
                assert all(s["stop"]-s["start"] >= m for s in segments)
                assert all(s["level"] in levels for s in segments)
                assert sum(min(x,cap) if cap is not None else x for x in losses) + penalty*len(out["cuts"]) == out["objective"]
                count += 1
    print(f"PASS {count} independent cut-mask oracle comparisons plus path reconstruction")


def check_match():
    rng = random.Random(457)
    for _ in range(100):
        a = sorted(rng.sample(range(12), rng.randrange(5)))
        b = sorted(rng.sample(range(12), rng.randrange(5)))
        tol = rng.randrange(4)
        best = (0, 0)
        for k in range(1, min(len(a),len(b))+1):
            for subset in itertools.combinations(a,k):
                for refs in itertools.permutations(b,k):
                    ds = [abs(x-y) for x,y in zip(subset,refs)]
                    if max(ds) <= tol:
                        best = min(best, (-k,sum(ds)))
        pairs = match(a,b,tol)
        assert (-len(pairs), sum(abs(x-y) for x,y in pairs)) == best
    print("PASS 100 independent unrestricted boundary-assignment comparisons")


def invoke(*args):
    return subprocess.run([sys.executable, "-B", *map(str, args)], cwd=ROOT, capture_output=True, text=True)


def check_review_regressions():
    from study import run
    try:
        fit([1e-200], [0], 1, 1, 1)
    except ValueError as exc:
        assert "underflow" in str(exc)
    else:
        raise AssertionError("a positive objective silently underflowed to zero")
    cfg = json.loads((ROOT/"protocol.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        run({**cfg, "match_tolerance": 0, "seed_count": 1}, out)
        saved = json.loads((out/"protocol.json").read_text())
        assert "0 samples" in saved["event_rule"]
        assert "one sample" not in saved["event_rule"]


def check_penalty_sensitivity():
    import gzip
    from sensitivity import sweep
    protocol = json.loads((ROOT/"protocol.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp)/"sensitivity"
        result = sweep(protocol, output)
        assert len(result) == 18
        for f in ("thresholds.csv","observations.csv.gz","protocol.json"):
            assert (output/f).read_bytes() == (ROOT/"results/sensitivity"/f).read_bytes()
        with gzip.open(output/"observations.csv.gz","rt") as stream:
            data = list(csv.DictReader(stream))
            assert len(data) == 3*3*2*12*24
        design = json.loads((output/"protocol.json").read_text())
        for name in ("penalty","cap","duration"):
            assert {float(r[name]) for r in data} == set(design[name+"_grid"])
        assert design["condition"] == "artifact" and "decision_rule" not in design
        assert all(r[3] == (r[4] if r[4] <= 12 else "") for r in result)
    print("PASS 5,184 held-out penalty/cap observations and 18 threshold comparisons")


def check_io():
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        result = invoke("burst.py", "study", dest)
        assert result.returncode == 0, result.stderr
        for name in ("trials.csv","cells.csv","summary.json","protocol.json","sample.json"):
            assert (dest/name).read_bytes() == (ROOT/"results"/name).read_bytes(), name
        result = invoke("burst.py", "fit", dest/"sample.json")
        assert result.returncode == 0 and json.loads(result.stdout) == json.loads((ROOT/"results/sample-fit.json").read_text())
        rows = list(csv.DictReader((dest/"trials.csv").open()))
        pairs = {}
        for r in rows:
            key = (r["seed"],r["duration"],r["pulse_level"],r["loss"])
            signal_fit = (r["objective"],r["cuts"],r["levels"])
            if r["kind"] == "artifact":
                pairs[key] = signal_fit
            elif r["kind"] == "state":
                assert pairs[key] == signal_fit
        invalid = json.loads((dest/"sample.json").read_text())
        for field, value in (("samples", []), ("samples", [float("nan")]), ("samples", "1"),
                             ("levels", []), ("penalty", -1), ("min_length", 65), ("cap", None)):
            bad = dest/"bad.json"
            bad.write_text(json.dumps({**invalid,field:value}))
            cmd = invoke("burst.py", "fit", bad)
            assert cmd.returncode == 2 and "Traceback" not in cmd.stderr
    raw = json.loads(invoke("v0/probe.py").stdout)
    assert raw == json.loads((ROOT/"v0/raw.json").read_text())
    print(f"PASS {len(rows)} reproduced trial rows, matched control fits, CLI and V0 checks")


if __name__ == "__main__":
    check_fitter()
    check_match()
    check_review_regressions()
    check_penalty_sensitivity()
    check_io()
