"""Verify the built wheel outside the source checkout, without global install."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    wheel = ROOT / "artifacts/package/history_witness-1.0.0-py3-none-any.whl"
    with tempfile.TemporaryDirectory(prefix=".package-check-", dir=ROOT) as tmp:
        target = Path(tmp) / "installed"
        install = subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps", "--target", str(target), str(wheel)], capture_output=True, text=True)
        if install.returncode:
            raise RuntimeError(install.stderr)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(target)
        witness = Path(tmp)/"witness.json"
        args = [sys.executable, "-m", "history_witness", "check", str(ROOT/"examples/pending-observed.jsonl"), "--witness", str(witness)]
        checked = subprocess.run(args, cwd=tmp, env=env, capture_output=True, text=True, timeout=20)
        if checked.returncode:
            raise RuntimeError(checked.stderr)
        verified = subprocess.run([sys.executable, "-m", "history_witness", "replay", str(witness)], cwd=tmp, env=env, capture_output=True, text=True, timeout=20)
        if verified.returncode:
            raise RuntimeError(verified.stderr)
        report = {"wheel": wheel.name, "isolated_install_exit": install.returncode,
                  "check_exit": checked.returncode, "replay_exit": verified.returncode,
                  "replay": json.loads(verified.stdout), "outside_source_cwd": True}
        (ROOT/"artifacts/package-verify.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
