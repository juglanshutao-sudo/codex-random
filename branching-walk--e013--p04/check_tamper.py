"""Regression against three independent corruptions of the V1 decision."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit", type=Path, default=ROOT/"audit.py")
    parser.add_argument("--expect-v1-gap", action="store_true", help="reproduce frozen V1 behavior")
    args = parser.parse_args()
    source = ROOT/"evidence"
    for field, length, bad in (("lower", 14, -.95), ("reduction", 24, .05), ("decision", None, "未通过")):
        with TemporaryDirectory(dir=ROOT) as tmp:
            folder = Path(tmp)
            for name in ("attempts.csv.gz", "blocks.csv"):
                (folder/name).symlink_to(source/name)
            report = json.loads((source/"results.json").read_text())
            target = next(row for row in report["results"] if row["n"] == length) if length else report
            target[field] = bad
            (folder/"results.json").write_text(json.dumps(report))
            result = subprocess.run([sys.executable, "-B", str(args.audit), str(folder)],
                                    capture_output=True, text=True)
            lines = (result.stderr or result.stdout).strip().splitlines()
            message = lines[-1] if lines else "(empty)"
            print(f"{field} n={length or '14,24'} exit={result.returncode}: {message}", flush=True)
            if args.expect_v1_gap:
                assert result.returncode == 0
            else:
                assert result.returncode != 0 and field in message and str(length or '14,24') in message


if __name__ == "__main__":
    main()
