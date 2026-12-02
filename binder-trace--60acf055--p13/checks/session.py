"""Capture an actual terminal lesson; stdout is the reproducible transcript."""
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    (["trace", "--file", "examples/capture.lambda", "--steps", "1", "--indices"], 0),
    (["alpha", "λv0.y", "λz.y"], 0),
    (["alpha", "λv0.y", "λy.y"], 1),
    (["trace", "--file", "examples/shadow.lambda", "--steps", "1", "--indices"], 0),
    (["trace", "--file", "examples/discard.lambda", "--strategy", "outer", "--steps", "2"], 0),
    (["trace", "--file", "examples/discard.lambda", "--strategy", "inner", "--steps", "2"], 0),
    (["trace", "--file", "examples/omega.lambda", "--steps", "2"], 0),
    (["trace", "--file", "examples/church-two.lambda", "--steps", "4"], 0),
    (["replay", "evidence/capture.json", "--step", "1", "--indices"], 0),
    (["replay", "evidence/capture.json", "--step", "0", "--explain"], 0),
    (["replay", "evidence/cross-scope.json", "--step", "0", "--indices", "--explain"], 0),
    (["trace", "λx."], 2),
]
for args, code in CASES:
    result = subprocess.run([sys.executable, "-B", "binder.py", *args], cwd=ROOT,
                            capture_output=True, text=True)
    print("$ python -B binder.py", shlex.join(args))
    print(result.stdout + result.stderr, end="")
    print(f"[exit {result.returncode}]\n")
    assert result.returncode == code
