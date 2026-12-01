"""Replay an original libarchive-produced disc and one divergent path table in memory."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PROJECT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print reports instead of the terminal walkthrough")
    args = parser.parse_args()
    case = bytearray(gzip.decompress((PROJECT / "demo/field-disc.iso.gz").read_bytes()))
    reports = {}
    with tempfile.TemporaryDirectory() as temp:
        image = Path(temp) / "field.iso"
        for scenario, expected in (("verified archive", 0), ("divergent MAPS extent", 1)):
            if expected:
                pvd = 16 * 2048
                table = int.from_bytes(case[pvd+148:pvd+152], "big") * 2048
                maps = table + 10  # The root's path-table row is always ten bytes.
                if case[maps+8:maps+12] != b"MAPS":
                    raise ValueError("bundled demonstration image has changed")
                case[maps+5] ^= 1
            image.write_bytes(case)
            cmd = [sys.executable, "-B", str(PROJECT / "disc_pathbook.py"), str(image)]
            proc = subprocess.run(cmd + (["--json"] if args.json else []), capture_output=True, text=True)
            if proc.returncode != expected:
                raise RuntimeError(f"{scenario}: expected {expected}, got {proc.returncode}: {proc.stdout} {proc.stderr}")
            if args.json:
                reports[scenario] = json.loads(proc.stdout)
            else:
                print(f"\n{scenario}  [exit {proc.returncode}]\n{proc.stdout}", end="")
    if args.json:
        print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
