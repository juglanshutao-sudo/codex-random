"""Optionally validate the two pinned upstream fixtures, without shipping them."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "d56ab29d7fc5d7ebdf6c236b80581224283808a9"
URL = f"https://raw.githubusercontent.com/FamilySearch/GEDCOM.io/{COMMIT}/testfiles/gedcom70/"
CASES = (
    ("remarriage2.ged", "68500c3d3debeaf8c56adc4250bbdf5d135658751febd34ba5666cac62f7f32e",
     "I1", "I2", [("@F1@", "partner", [7,13,21,22]), ("@F3@", "partner", [9,14,33,34])]),
    ("maximal70-tree1.ged", "94be2a7640c19f57b1d5fc4d06aa8e18c534a83f7f9eb6ed0d187965dc0a7b66",
     "I4", "I1", [("@F1@", "to_parent", [9,11,34,48])]),
)


def run(local):
    with tempfile.TemporaryDirectory() as directory:
        for name, expected_hash, start, end, expected in CASES:
            if local:
                data = (local / name).read_bytes()
            else:
                with urlopen(URL + name, timeout=30) as response:
                    data = response.read()
            digest = hashlib.sha256(data).hexdigest()
            if digest != expected_hash:
                raise ValueError(f"{name}: unexpected SHA-256 {digest}")
            path = Path(directory) / name
            path.write_bytes(data)
            result = json.loads(subprocess.check_output([
                sys.executable, str(ROOT / "kinship.py"), "path", str(path), start, end, "--json"]))
            if (result["total_paths"] != len(expected) or result["diagnostics"] or
                    result["distance"] != 1 or result["truncated"]):
                raise ValueError(f"{name}: wrong path count, length or diagnostics")
            edges = [p[0] for p in result["paths"]]
            witnesses = [(e["family"], e["type"], [r["line"] for r in e["evidence"]]) for e in edges]
            physical = data.decode("utf-8-sig").split("\n")
            if witnesses != expected or any(row["text"] != physical[row["line"]-1]
                                            for edge in edges for row in edge["evidence"]):
                raise ValueError(f"{name}: incorrect evidence")
            print(f"{name} {digest} {start} -> {end}: {witnesses}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, metavar="DIR",
                        help="read already acquired official files from this directory")
    args = parser.parse_args()
    try:
        run(args.local)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"verification failed: {exc}\n")
