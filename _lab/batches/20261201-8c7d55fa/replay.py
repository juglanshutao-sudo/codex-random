"""Exercise released entry points from isolated copies of one Git revision (Python 3.12+)."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COMMANDS = {
    "P01": ["python -m unittest -q", "python study.py case --ratio 1/2 --k 44"],
    "P02": ["python -m unittest -q", "python reproduce.py verified", "python saddle.py case"],
    "P03": ["python -m unittest -q", "python witness.py --input examples/reversal.json --oracle"],
    "P04": ["python -m unittest -q", "python run_study.py --out verified"],
    "P05": ["python -m unittest -q", "python prove_shot.py", "python framehold.py verify examples/review"],
    "P06": ["python -m unittest discover -s tests -q", "python ods_slice.py slice examples/dispatch.ods --sheet Shipments --range B1:F4 --format jsonl"],
    "P07": ["python -m unittest discover -s tests -q", "python sidebreak.py examples/night-ferry.json --all"],
    "P08": ["python -m unittest -q", "python plotroute.py audit examples/postcard.json examples/postcard-output"],
    "P09": ["node tests/engine.test.mjs", "python tests/browser.py"],
    "P10": ["node tests/engine.mjs", "python tests/browser.py --out verified", "python tests/reprint.py"],
    "P11": ["python tests/flow.py", "python volvelle.py check sample", "python tests/printed_edges.py sample"],
    "P12": ["python -m unittest discover -s tests -q", "python demo.py verified"],
    "P13": ["python -m unittest discover -s tests -q", "python tests/domain_study.py", "python nullcheck.py examples/billing.json --sqlite --json"],
    "P14": ["python -m unittest -q tests", "python verify.py", "python compare.py"],
    "P15": ["python -m unittest discover -s tests -q", "python audit.py --scipy", "bash demo.sh"],
    "P16": ["python -m unittest discover -s tests -q", "python slack_span.py examples/teaching-rig.json", "python verify_oracle.py"],
}


def run_project(row, revision):
    slot = row["slot"]
    project = row["path"]
    obj = f"{revision}:{project}"
    tree = subprocess.check_output(["git", "rev-parse", obj], cwd=ROOT, text=True).strip()
    archive = subprocess.check_output(["git", "archive", "--format=tar", obj], cwd=ROOT)
    checks = []
    with tempfile.TemporaryDirectory(prefix="lab-replay-") as tmp:
        work = Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(work, filter="data")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", MPLCONFIGDIR=str(work / ".mpl"),
                   OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
        for command in COMMANDS[slot]:
            args = shlex.split(command)
            if args[0] == "python":
                args[0] = sys.executable
            result = subprocess.run(args, cwd=work, env=env, capture_output=True, timeout=300)
            checks.append({"command": command, "exit": result.returncode,
                           "stdout_bytes": len(result.stdout),
                           "stdout_sha256": hashlib.sha256(result.stdout).hexdigest(),
                           "stderr_bytes": len(result.stderr),
                           "stderr_sha256": hashlib.sha256(result.stderr).hexdigest()})
            if result.returncode:
                err = (result.stdout + result.stderr).decode(errors="replace")[-3000:]
                raise RuntimeError(f"{slot} {command}\n{err}")
    return {"slot": slot, "project": project, "tree": tree, "checks": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--slot", action="append", choices=COMMANDS)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    revision = subprocess.check_output(["git", "rev-parse", args.ref + "^{commit}"], cwd=ROOT, text=True).strip()
    manifest = (HERE / "batch.json").relative_to(ROOT).as_posix()
    rows = json.loads(subprocess.check_output(["git", "show", f"{revision}:{manifest}"], cwd=ROOT))["projects"]
    selected = [row for row in rows if args.slot is None or row["slot"] in args.slot]
    with ThreadPoolExecutor(max_workers=3) as pool:
        tested = list(pool.map(lambda row: run_project(row, revision), selected))
    report = {"revision": revision, "python": platform.python_version(), "platform": platform.platform(), "projects": tested}
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(rendered)
    else:
        print(rendered, end="")
    print(f"{len(tested)} projects; {sum(len(row['checks']) for row in tested)} successful commands.", file=sys.stderr)


if __name__ == "__main__":
    main()
