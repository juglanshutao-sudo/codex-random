"""Re-run all published calculations in a temporary directory, then byte-compare."""
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def command(*args):
    return subprocess.check_output([sys.executable, *args], cwd=ROOT, env=env)


def check(path, actual):
    if path.read_bytes() != actual:
        raise SystemExit(f"Regeneration disagrees with {path.name}")


def main():
    command("-m", "unittest", "-v")
    evidence = ROOT / "evidence"
    check(evidence / "v0.csv", command("feasibility.py"))
    check(evidence / "replay.json", command("loom.py", "replay", "examples/resonance.json"))
    with TemporaryDirectory() as tmp:
        print(command("loom.py", "study", tmp).decode().strip())
        for name in ("sweep.csv", "primary-raw.csv", "theorem.csv", "uniform-weight.csv",
                     "summary.json", "gap-profile.svg"):
            check(evidence / name, (Path(tmp) / name).read_bytes())
        for distance in (4, 6, 30, 36, 66):
            command("loom.py", "stream", tmp, "--distance", str(distance))
            for name in ("stream-phases.csv", "stream-summary.csv", "stream-design.json"):
                check(evidence/"stream"/str(distance)/name, (Path(tmp)/name).read_bytes())
    print("Reproduction passed.")


if __name__ == "__main__":
    main()
