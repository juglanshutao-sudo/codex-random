"""Replay documented labels and damaged records through the public CLI."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def call(action, data, required=""):
    return subprocess.run([sys.executable, "-B", str(ROOT / "crate_ai.py"), action,
                           "--year", "2026", "--require", required],
                          input=data, capture_output=True)


def main():
    for case in json.loads((ROOT / "examples/receiving.json").read_text()):
        source = case["source"]
        print(case["label"], "|", json.dumps(source))
        inspection = call("inspect", source.encode(), case["require"])
        if inspection.returncode == 2:
            error = json.loads(inspection.stderr)["error"]
            print("  ERROR", error["code"], error["span"], error["message"])
            continue
        inspection.check_returncode()
        report = json.loads(inspection.stdout)
        for field in report["fields"]:
            print(" ", field["ai"], field["title"], field["value_span"], "=", field["interpreted"])
        encoded = call("encode", source.encode())
        encoded.check_returncode()
        reopened = call("bracket", encoded.stdout)
        reopened.check_returncode()
        assert reopened.stdout.decode().rstrip("\n") == report["bracketed"]
        print("  scan", json.dumps(encoded.stdout.decode()), "=>", report["bracketed"])


if __name__ == "__main__":
    main()
