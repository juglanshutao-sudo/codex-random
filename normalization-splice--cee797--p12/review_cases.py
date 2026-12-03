"""Replay the independent review's two failing CLI inputs and the true reorder control."""
import json
from pathlib import Path
import subprocess
import sys

CLI = str(Path(__file__).resolve().parent / "splice.py")
results = {}
for name, chunks in [
    ("intra_only_reorder", ["A\u0316\u0334", "\u0301"]),
    ("true_cross_reorder", ["\u0301", "\u0323"]),
]:
    r = subprocess.run([sys.executable, "-B", CLI, "inspect"], input=json.dumps(chunks).encode(),
                       capture_output=True, check=True)
    report = json.loads(r.stdout)
    results[name] = dict(chunks=chunks, nfc=report["nfc_codepoints"],
                         events=[e["kind"] for e in report["events"]],
                         first_difference=report["first_difference"])
for value in (0, 1 << 100, 1):
    r = subprocess.run([sys.executable, "-B", CLI, "normalize", "--read-size", str(value)],
                       input="A\u0301".encode(), capture_output=True)
    results[f"read_size_{value}"] = dict(code=r.returncode, stdout_hex=r.stdout.hex(),
                                       error=r.stderr.decode().splitlines()[-1:] or None,
                                       traceback=b"Traceback" in r.stderr)
print(json.dumps(results, ensure_ascii=False, indent=2))
