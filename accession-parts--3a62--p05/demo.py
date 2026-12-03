"""Replay six independent accession commands against authored sample bags."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "samples"


def run(work):
    ledger = work / "arrivals.sqlite"
    command = [sys.executable, "-B", str(HERE / "accession.py"),
               "--ledger", str(ledger), "--sender", "Field Survey Office"]
    steps = []
    def call(action, target, code):
        process = subprocess.run([*command, action, str(target)], text=True, capture_output=True)
        if process.returncode != code:
            raise RuntimeError(process.stdout + process.stderr)
        data = json.loads(process.stdout or process.stderr)
        steps.append(dict(action=action, target=Path(target).name, exit=code, result=data))
        return data
    one, two = (SAMPLES / f"field-notes-{i:02}" for i in (1, 2))
    assert call("receive", two, 0)["status"]["missing_ranges"] == [[1, 1]]
    assert call("receive", two, 0)["decision"] == "retransmission"
    damaged = work / "damaged"
    shutil.copytree(one, damaged)
    (damaged / "data/register.csv").write_text("Truncated during transfer.\n")
    assert "mismatch" in call("receive", damaged, 2)["error"]
    assert call("receive", one, 0)["status"]["state"] == "complete"
    alternate = work / "conflicting-ordinal"
    shutil.copytree(two, alternate)
    # A validly repacked but contradictory copy: a new external ID claims the same slot.
    info = alternate / "bag-info.txt"
    info.write_text(info.read_text().replace("DEPOSIT-17", "DEPOSIT-19"))
    (alternate / "tagmanifest-sha256.txt").unlink()
    assert call("receive", alternate, 3)["status"]["state"] == "needs_review"
    assert call("history", "FIELD-84", 0)["receipt_count"] == 4
    return steps


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        print(json.dumps(run(Path(temp)), ensure_ascii=False, indent=2))
