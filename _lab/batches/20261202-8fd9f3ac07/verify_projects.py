"""Run the batch's public project tests in temporary copies of their recorded Git versions."""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SUITES = {
    1: ["-m unittest -v"], 2: ["-m unittest -v"], 3: ["-m unittest -v"],
    4: ["-m unittest -v", "verify_certificate.py results/certificates.jsonl",
        "verify_certificate.py results/stress-certificates.jsonl"],
    5: ["-m unittest -v"], 6: ["-m unittest discover -s tests -v", "folio.py check demo"],
    7: ["-m unittest discover -s checks -v", "checks/oracle.py"],
    8: ["-m unittest discover -s tests -v"], 9: ["-m unittest discover -s tests -v", "tests/check_midi.py"],
    10: ["node tests/oracle.cjs", "node tests/strategy.cjs", "tests/browser.py", "tests/replay.py"],
    11: ["node tests/identity.mjs", "tests/flow.py --out ../afterlight-evidence",
         "tests/registration.py ../afterlight-proof", "tests/journal.py ../afterlight-journal"],
    12: ["-m unittest -v"], 13: ["-m unittest discover -s tests -v"],
    14: ["-m unittest discover -s tests -v"],
    15: ["node tests/engine.test.mjs", "tests/browser.py"],
    16: ["-m unittest discover -s tests -v", "stereofold.py verify examples/pelagic-bell"],
}


def run_slot(number):
    slot = f"P{number:02}"
    meta, = ROOT.glob(f"*--8fd9--{slot.lower()}/project.json")
    data = json.loads(meta.read_text())
    project = data["project_path"]
    revision = data["verified_code_commit"]
    archive = subprocess.check_output(["git", "archive", revision, "--", project], cwd=ROOT)
    checks = []
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(tmp, filter="data")
        for invocation in SUITES[number]:
            args = invocation.split()
            if args[0] != "node":
                args = [sys.executable, "-B", *args]
            result = subprocess.run(args, cwd=Path(tmp) / project,
                                    env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                                    text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            summary = result.stdout.strip().splitlines()
            if result.returncode:
                print(result.stdout, file=sys.stderr, flush=True)
            count = re.search(r"^Ran (\d+) tests? in ", result.stdout, re.M)
            checks.append(dict(command=invocation, exit_code=result.returncode,
                               **({"unittest_cases": int(count.group(1))} if count else {})))
            print(slot, invocation, "exit", result.returncode, summary[-1][:100] if summary else "", flush=True)
    return dict(slot=slot, project=project, code_commit=revision, checks=checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", type=int, help="one or more slot numbers, default 1 through 16")
    parser.add_argument("--output", type=Path, help="write machine-readable verification results")
    args = parser.parse_args()
    rows = [run_slot(n) for n in args.slots or range(1, 17)]
    if args.output:
        args.output.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
    return any(check["exit_code"] for row in rows for check in row["checks"])


if __name__ == "__main__":
    raise SystemExit(main())
