"""Reproduce the editor's handoff using only the installed Python interpreter."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parent


def run(*args, expected=0):
    result = subprocess.run([sys.executable, BASE / "cueproof.py", *map(str, args)],
                            capture_output=True, text=True)
    if result.returncode != expected:
        raise RuntimeError(f"expected {expected}, got {result.returncode}\n{result.stderr}")
    return result.stdout


def verify():
    source = BASE / "examples/edit-export.vtt"
    golden = BASE / "examples/two-speakers.vtt"
    with tempfile.TemporaryDirectory() as tmp:
        review = Path(tmp) / "review.json"
        output = Path(tmp) / "repaired.vtt"
        report = json.loads(run("check", source, "--json", expected=1))
        run("plan", source, "-o", review)
        run("apply", source, review, "-o", output)
        data = output.read_bytes()
        if data != golden.read_bytes():
            raise ValueError("reviewed output differs from original golden bytes")
        second = json.loads(run("plan", output))
        if second["edits"]:
            raise ValueError("second plan contains edits")
        print("Original input:", len(source.read_bytes()), "bytes")
        print("Reviewed line numbers:", [i["line"] for i in report["issues"]])
        print("Golden match:", len(data), "bytes, sha256", hashlib.sha256(data).hexdigest())
        print("Second plan:", len(second["edits"]), "edits")
        print("Default profile:", run("check", output).strip())
        print("Single-lane review:", run("check", output, "--single-lane", expected=1).strip())


if __name__ == "__main__":
    verify()
