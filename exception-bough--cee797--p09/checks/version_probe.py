"""Observe a native single-replacement raise and run the product on the same input."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

from native import native_tree, encode

ROOT = Path(__file__).resolve().parents[1]


def measure(app):
    sample = ROOT / "examples/patch-boundary.json"
    doc = json.loads(sample.read_text())
    ids = {}
    tree = native_tree(doc["tree"], ids)
    replacement = native_tree(doc["handlers"][0]["exception"], ids)
    try:
        try:
            raise tree
        except* ValueError:
            raise replacement
    except Exception as end:
        actual = encode(end, ids)
    cli = subprocess.run([sys.executable, "-B", app, str(sample)], capture_output=True, text=True)
    return {"runtime": f"{platform.python_implementation()} {platform.python_version()}",
            "native": actual, "cli_exit": cli.returncode, "cli_stderr": cli.stderr.strip(),
            "cli_final": json.loads(cli.stdout)["final"] if cli.returncode == 0 else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", default=str(ROOT / "bough.py"), help="optional frozen application")
    parser.add_argument("--check", action="store_true", help="assert the current version contract")
    args = parser.parse_args()
    row = measure(args.app)
    print(json.dumps(row, sort_keys=True, ensure_ascii=False))
    if args.check:
        if sys.version_info < (3, 11, 4):
            assert row["native"]["group"] == "" and len(row["native"]["children"]) == 1
            assert row["cli_exit"] == 2 and "3.11.4+" in row["cli_stderr"]
        else:
            assert row["native"]["id"] == "new" and row["cli_final"] == row["native"]
            assert row["cli_exit"] == 0 and not row["cli_stderr"]
