"""Regression for S15-1: compare WAV sample indices and exact CSV instants."""
import csv
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

RATE = 24000
HERE = Path(__file__).resolve().parent


def probe(tmp, label, middle, end):
    score = tmp / (label + ".vgs")
    out = tmp / label
    score.write_text(f"title Grid\nseed 11\n0 u 110 0 .2 0\n{middle} i 140 .7 .8 6\n{end} e 100 0 .3 0\n")
    subprocess.run([sys.executable, "-B", HERE/"vowel_glass.py", score, out], check=True, capture_output=True)
    with wave.open(str(out/"voice.wav")) as wav:
        n = wav.getnframes()
    rows = list(csv.DictReader((out/"trace.csv").read_text().splitlines()))
    times = [Decimal(row["seconds"]) for row in rows]
    endpoint = Fraction(end)
    assert Fraction(n-1, RATE) < endpoint <= Fraction(n, RATE), (label, n, end)
    assert times == sorted(set(times)) and times[-1] == Decimal(end), times
    assert Decimal(middle) in times and Decimal(".03") in times
    point = rows[times.index(Decimal(middle))]
    assert float(point["f2_hz"]) == 2270 and float(point["base_hz"]) == 140
    return {"frames": n, "seconds_near_0.03": [str(t) for t in times if abs(t-Decimal(".03")) < Decimal(".00001")], "endpoint": str(times[-1])}


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        cases = (("review", ".030000001", ".10001"), ("on_grid", ".03", ".1"),
                 ("beyond_float_resolution", ".030000000000000000001", ".100000000000000000001"),
                 ("before_sample", ".030001", ".099999999999999999999"))
        print(json.dumps({tag: probe(Path(folder), tag, mid, end) for tag, mid, end in cases}, indent=2))
