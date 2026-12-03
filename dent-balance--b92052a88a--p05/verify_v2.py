"""Replay the failed-output and unit challenges from the independent review."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(*args, code=0):
    result = subprocess.run([sys.executable, "dent.py", *map(str, args)], cwd=ROOT,
                            capture_output=True, text=True)
    assert result.returncode == code, (args, result.stdout, result.stderr)
    return result.stdout


def main():
    with tempfile.TemporaryDirectory() as folder:
        previous = Path(folder) / "previous.csv"
        missing = Path(folder) / "uncreated.csv"
        diagnostic = Path(folder) / "no-plan.json"
        run("examples/studio-16.json", "--format", "csv", "-o", previous)
        original = previous.read_bytes()
        for path in (previous, missing):
            run("examples/impossible.json", "--format", "csv", "-o", path, code=3)
        assert previous.read_bytes() == original and not missing.exists()
        run("examples/impossible.json", "--format", "json", "-o", diagnostic, code=3)
        assert not diagnostic.exists()
        run("examples/impossible.json", "--save-diagnostic", "--format", "json", "-o", diagnostic, code=3)
        report = json.loads(diagnostic.read_text())
        assert report["sheet"] == [] and len(report["rejected"]) == 2
        run("examples/impossible.json", "--save-diagnostic", "--format", "csv", "-o", previous, code=2)
        assert previous.read_bytes() == original
        print(f"Previous {len(original)}-byte worksheet preserved; new worksheet absent; explicit JSON diagnostic has two rejected reeds.")
        labels = run("examples/metric-studio.json").splitlines()[:3]
        assert "Target: 8.5 ends/cm" in labels[0] and "14 cm" in labels[1]
        assert "≈7.9333 ends/cm" in labels[2] and "15 cm" in labels[2]
        print(*labels, sep="\n")
        inch = run("examples/studio-16.json")
        assert "16 ends/in" in inch and "1 in" in inch
        # Both labels round to the same value, but exact ranking must prefer Z.
        job = json.loads((ROOT / "examples/studio-16.json").read_text())
        job.update(ends=10, target={"value": 10, "unit": "ends/in"})
        job["reeds"] = [dict(name=k, unit="dents/in", density=v, max_per_dent=1, usable_dents=10)
                        for k, v in [("A", "10.000042"), ("Z", "10.000041")]]
        path = Path(folder) / "near.json"
        path.write_text(json.dumps(job))
        text = run(path)
        assert "1. Z   ≈10 ends/in" in text and "2. A   ≈10 ends/in" in text
        report = json.loads(run(path, "--format", "json"))
        assert report["ranked"][0]["actual_epi"] == "10000041/1000000"
        print("Inch job retains inch labels. Both near-tie labels ≈10; exact JSON ranks Z before A.")


if __name__ == "__main__":
    main()
