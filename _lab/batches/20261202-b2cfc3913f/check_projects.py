"""Run the sixteen projects' local regression suites from one frozen Git tree."""
import argparse
import io
import json
import os
import platform
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
SPECIAL = {
    "P09": [["node", "verify.js"]],
    "P10": [["node", "tests/spike.cjs"], ["node", "tests/review-fit.cjs"]],
    "P11": [["node", "check_tear.js"], ["node", "check_fibers.js"]],
    "P12": [["node", "tests/edges.mjs"], ["node", "tests/campaign.mjs"]],
}


def check(project, source, temporary):
    slot, path = project["slot"], project["path"]
    tree = subprocess.check_output(["git", "rev-parse", f"{source}:{path}"], text=True, cwd=ROOT).strip()
    archive = subprocess.check_output(["git", "archive", "--prefix=" + path + "/", tree], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
        bundle.extractall(temporary, filter="data")
    commands = SPECIAL.get(slot, [[sys.executable, "-B", "-m", "unittest", "-q"]])
    runs = []
    for command in commands:
        result = subprocess.run(command, cwd=temporary / path, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        runs.append(dict(command=command, exit_code=result.returncode, output=result.stdout.strip()))
    return dict(slot=slot, path=path, tree=tree, runs=runs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", nargs="?", default="HEAD")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source = subprocess.check_output(["git", "rev-parse", "--verify", args.ref + "^{commit}"], cwd=ROOT, text=True).strip()
    projects = json.loads((BATCH / "selection.json").read_text())
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=3) as workers:
        results = list(workers.map(lambda project: check(project, source, Path(tmp)), projects))
    data = dict(ref=source, python=platform.python_version(),
                node=subprocess.check_output(["node", "--version"], text=True).strip(), projects=results)
    args.out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    for item in results:
        print(item["slot"], *(r["exit_code"] for r in item["runs"]))
    return int(any(r["exit_code"] for item in results for r in item["runs"]))


if __name__ == "__main__":
    sys.exit(main())
