"""Verify committed research evidence without rewriting it."""
import csv
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
from cli import read_pgm
from rowwitness import Trial, predictor, reconstruct
from study import check_decode, run

ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def read_rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    committed = ROOT/"evidence"
    subprocess.run([PYTHON, str(ROOT/"verify_v0.py")], check=True, env=ENV)
    assert predictor(4, 3, 0, 1) == 3
    assert predictor(4, 0, 3, 1) == 3
    for rows in ([b"\x00"], [b"\xff"], [bytes(range(256))],
                 [b"\xff", b"\x00", b"\x80", b"\xff"]):
        trial = Trial(rows)
        for mode in range(5):
            check_decode(trial, (mode,)*len(rows), rows)
        *_, initial, best, _, trace = trial.search(0)
        assert initial == best and not trace
    try:
        list(reconstruct(b"\x05\x00",1,1))
    except ValueError:
        pass
    else:
        raise AssertionError("invalid mode accepted")
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for header in (b"P5\n# first comment\n3 1\n255\n", b"P5\r\n3 1\r\n255\r\n", b"P5 3 1 255\r", b"P5\v3\f1 0255# maxval comment\n", b"P5 3 1 255\v"):
            path = directory/"binary.pgm"
            path.write_bytes(header + b"\n# ")
            assert read_pgm(path) == [b"\n# "]
        png = directory/"roundtrip.png"
        encoded = subprocess.run([PYTHON, str(ROOT/"cli.py"), str(committed/"example.pgm"), str(png)],
                                 check=True, env=ENV, capture_output=True, text=True)
        assert json.loads(encoded.stdout)["png_bytes"] == png.stat().st_size
        assert png.read_bytes() == (committed/"example.png").read_bytes()
        # Contrast local mode replacement with a complete search on the review fixture.
        for strategy in ("search", "exact"):
            target = directory / (strategy + ".png")
            example = committed / "counterexample.pgm"
            result = subprocess.run([PYTHON, "cli.py", str(example), str(target), "--strategy", strategy],
                                    check=True, env=ENV, capture_output=True, text=True)
            info = json.loads(result.stdout)
            label = "greedy" if strategy == "search" else "exact"
            assert info == json.loads((committed / f"counterexample-{label}.json").read_text())
            assert target.read_bytes() == (committed / f"counterexample-{label}.png").read_bytes()
            check_decode(Trial(read_pgm(example)), info["modes"], read_pgm(example))
        invalid = subprocess.run([PYTHON, "cli.py", str(committed / "example.pgm"),
                                  str(directory / "too-large.png"), "--strategy", "exact"],
                                 env=ENV, capture_output=True)
        assert invalid.returncode == 2 and not (directory / "too-large.png").exists()
        report = run(directory)
        for name in ("trials.csv","probes.csv","certificates.csv","strata.csv",
                     "example.png","example.pgm","results.json"):
            assert (directory/name).read_bytes() == (committed/name).read_bytes(), (
                f"{name} differs from reference; compare evidence/versions.json with runtime")
        records = read_rows(directory/"trials.csv")
        assert len({(r["stratum"], r["seed"]) for r in records}) == 24
        assert all(int(r["png_bytes"])-int(r["idat_bytes"]) == 57 for r in records)
        probes = read_rows(directory/"probes.csv")
        assert max(Counter((r["stratum"],r["seed"]) for r in probes).values()) <= 60
        certs = read_rows(directory/"certificates.csv")
        assert all(int(r["heuristic_gap"]) >= 0 and int(r["search_gap"]) >= 0 for r in certs)
        print(json.dumps(report, ensure_ascii=False))
        print("OK: 24 sources, 216 two-decoder checks, 5000 exhaustive scores, reproducible CLI and CSV")


if __name__ == "__main__":
    main()
