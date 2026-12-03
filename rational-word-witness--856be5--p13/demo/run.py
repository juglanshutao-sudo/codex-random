#!/usr/bin/env python3
"""Reproduce the model replacement, a regression, and failure handling through the CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent


def cli(*args, expected=0):
    res = subprocess.run([sys.executable, "rww.py", *map(str, args)], cwd=ROOT,
                         text=True, capture_output=True)
    if res.returncode != expected:
        raise RuntimeError(f"{args}: exit {res.returncode}; {res.stdout} {res.stderr}")
    return json.loads(res.stdout)


def main():
    with tempfile.TemporaryDirectory() as space:
        target = Path(space) / "result.json"
        for name in ("account-equivalent", "account-regression", "cancel", "fourth-difference",
                     "empty-witness", "first-token"):
            path = f"examples/{name}.json"
            proof = cli("compare", path)
            target.write_text(json.dumps(proof))
            validity = cli("verify", path, target)
            if proof["status"] == "different":
                values = cli("evaluate", path, json.dumps(proof["word"]))
                print(f"{name}: word={proof['word']} left={values['left_value']} "
                      f"right={values['right_value']} difference={values['difference']} [{validity['status']}]")
            else:
                print(f"{name}: equivalent; basis dimension={len(proof['basis'])} [{validity['status']}]")
        pair = "examples/account-equivalent.json"
        damaged = cli("compare", pair)
        damaged["closure"]["deposit"][0][0] = "99"
        target.write_text(json.dumps(damaged))
        for res in (cli("verify", pair, target, expected=2),
                    cli("compare", "examples/invalid-denominator.json", expected=2),
                    cli("compare", pair, "--work", 1, expected=3)):
            print(f"{res['status']}: {res['reason']}")


if __name__ == "__main__":
    main()
