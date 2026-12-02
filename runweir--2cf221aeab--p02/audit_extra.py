"""Regression for payload precision and exact sliding rank under eviction."""
from collections import deque
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from model import LagWindow


def check_payload():
    payload = r'{"sample":10000000000000001.0,"readings":[0.100000000000000000001,"1e3000",{"large":7.01e3000,"small":4.3e-4000}]}'
    rows = [f'{{"time":{1-i},"arrival":{1+i},"value":{payload}}}' for i in range(2)]
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder)/"result"
        subprocess.run([sys.executable, "runweir.py", "replay", "-", str(out)],
                       input="\n".join(rows), text=True, check=True)
        for name in ("main", "late"):
            row = json.loads((out/f"{name}.jsonl").read_text(), parse_float=Decimal)
            assert row["value"] == json.loads(payload, parse_float=Decimal), name


def check_deep_payload():
    with tempfile.TemporaryDirectory() as folder:
        for depth in (600, 20000):
            nested = "[" * depth + "123.000" + "]" * depth
            source = '{"time":1,"arrival":1,"value":' + nested + '}'
            target = Path(folder) / str(depth)
            run = subprocess.run([sys.executable, "runweir.py", "replay", "-", str(target)],
                                 input=source, text=True, capture_output=True)
            if depth == 600:
                assert run.returncode == 0 and nested in (target / "main.jsonl").read_text()
            else:
                assert run.returncode == 2 and "line 1" in run.stderr and not target.exists()


def check_rank():
    rng = random.Random(271)
    noise = [rng.randrange(33) for _ in range(2000)]
    samples = noise + list(reversed(noise[:256])) + [31]*256
    checks = 0
    for size in (1, 2, 17, 64, 257):
        for q in (Fraction(1, 20), Fraction(1, 2), Fraction(19, 20), Fraction(1)):
            estimator = LagWindow(size, q)
            window = deque(maxlen=size)
            for value in samples:
                window.append(value)
                reference = sorted(window)[(len(window)*q.numerator-1)//q.denominator]
                assert estimator.observe(value) == reference
                checks += 1
    print(f"{checks} online ranks matched freshly sorted windows")


if __name__ == "__main__":
    check_payload()
    check_deep_payload()
    print("Both output streams preserved nested high-precision and extreme-exponent JSON numbers.")
    check_rank()
