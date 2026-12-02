"""Run the public CLI through an interrupted and replayed warehouse transfer."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def run():
    project = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "warehouse.pv"

        def call(*args, code=0):
            proc = subprocess.run([sys.executable, "-B", str(project / "vault.py"), str(path), *args],
                                  capture_output=True, text=True)
            assert proc.returncode == code, proc.stderr
            return json.loads(proc.stdout) if proc.stdout else None

        call("init")
        call("batch", str(project / "examples/inventory.json"))
        before = call("scan", "--start", "A", "--stop", "C")
        transfer = str(project / "examples/transfer.json")
        call("batch", transfer, "--crash-at", "half-root", code=81)
        recovered = call("scan", "--start", "A", "--stop", "C")
        assert before == recovered
        interim = call("check")
        assert interim["generation"] == 1 and not interim["slots"][0]["valid"]
        receipt = call("batch", transfer)
        after = call("scan", "--start", "A", "--stop", "C")
        assert dict(after)["A-01"] == "10" and dict(after)["B-01"] == "8" and "B-03" not in dict(after)
        return {"before_A_through_B": before, "recovered_A_through_B": recovered,
                "check_after_half_root": interim, "replay_receipt": receipt,
                "after_A_through_B": after, "final_check": call("check")}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
