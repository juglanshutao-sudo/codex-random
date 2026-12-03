"""Run in the frozen loadmix project; report whether the documented n=256 returns exact probabilities."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

case = json.loads(Path("examples/reversal.json").read_text())
case.update(light="0.1234567890123456", heavy="0.8765432109876543")
with TemporaryDirectory() as tmp:
    path = Path(tmp) / "case.json"
    path.write_text(json.dumps(case))
    for size in (16, 64, 128, 256):
        result = subprocess.run([sys.executable, "loadmix.py", "inspect", str(path), "--n", str(size)],
                                capture_output=True, text=True)
        print(f"n={size} exit={result.returncode} chars={len(result.stdout)} stderr={result.stderr.strip()}")
        if result.returncode:
            raise SystemExit(result.returncode)
        # The trusted verifier alone may parse the large outputs; the tested CLI uses default limits.
        if hasattr(sys, "set_int_max_str_digits"):
            sys.set_int_max_str_digits(0)
        laws = json.loads(result.stdout)["sampling"]["probabilities"]
        for law in laws.values():
            assert sum(map(Fraction, law.values())) == 1
        print("two exact probability totals equal 1")
