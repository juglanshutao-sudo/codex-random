"""Run exhaustive certificate, boundary/replay checks, and fixed-seed RNG diagnostics."""
import json
import subprocess
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from certify import ascending, certify
from sampler import CountedRandom, Sampler

ROOT = Path(__file__).resolve().parent


def tests():
    certificate = certify()
    trials = []
    for method, k in (("whole", 0), ("window", 0), ("window", 2), ("window", 6), ("dp", 6)):
        for mode in ("exact", "float"):
            engine = Sampler(6, k, Fraction(2, 3), method, mode)
            def run():
                return engine.draw(CountedRandom(45), 2500, trace_limit=10)
            rec = run()
            assert rec == run()
            assert rec["attempts"] == sum(rec["rejected"].values()) + 2500
            seen = Counter(map(tuple, rec["samples"]))
            expected = set(ascending(6))
            assert set(seen) == expected
            target = 2500 / len(expected)
            chi = sum((seen[s] - target)**2 / target for s in expected)
            assert chi < 42, (method, mode, chi)
            trials.append(dict(method=method, k=k, mode=mode, chi_square=round(chi, 5),
                               attempts=rec["attempts"], accepted=rec["accepted"]))
    for method in ("dp", "whole", "window"):
        assert Sampler(0, 0, Fraction(1, 2), method).draw(CountedRandom(0), 2)["samples"] == [[], []]
    cmd = [sys.executable, "-B", str(ROOT / "run.py")]
    for args in (["--n", "1", "--k", "2"], ["--n", "-1"], ["--q", "1"],
                 ["--q", "0"], ["--q", "1/0"], ["--batch", "0"], ["--trace", "-1"],
                 ["--batch", "2", "--limit", "1"]):
        resp = subprocess.run(cmd + args, capture_output=True)
        assert resp.returncode == 2 and b"error:" in resp.stderr
    sample_files = sorted((ROOT / "samples").glob("*-replay.json"))
    assert len(sample_files) == 2
    for path in sample_files:
        stored = json.loads(path.read_text())
        args = [value for key, val in stored["input"].items() for value in ("--" + key, str(val))]
        replay = json.loads(subprocess.check_output(cmd + args))
        for field in ("samples", "attempts", "accepted", "rejected", "requested_bits", "trace",
                      "theoretical_acceptance_fraction"):
            assert stored[field] == replay[field], field
    sample = json.loads((ROOT / "samples/exact-replay.json").read_text())
    assert all(sample["rejected"].values())
    return {"certificate": certificate, "diagnostic_n": 6, "diagnostic_df": 10,
            "diagnostic_fixed_seed": 45, "rng_diagnostics": trials,
            "empty_cases": 3, "cli_errors": 8, "replayed_files": len(sample_files)}


if __name__ == "__main__":
    print(json.dumps(tests(), indent=2))
