"""Run the documented project smoke tests in isolated copies."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PLAN = json.loads((HERE / "selection.json").read_text())

def verify(project):
    slot = project["slot"]
    original = ROOT / project["project_path"]
    with tempfile.TemporaryDirectory(prefix="verify-" + slot + "-") as scratch:
        local = Path(scratch) / project["project_path"]
        shutil.copytree(original, local, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        meta = json.loads((local / "project.json").read_text())
        if meta["project_id"] != project["project_id"] or meta["batch_id"] != PLAN["batch"]:
            raise ValueError(f"{slot} identity mismatch")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", MPLCONFIGDIR=str(Path(scratch) / "mpl"))
        result = subprocess.run([sys.executable, "-B", "verify.py"], cwd=local, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                timeout=360)
        return {"slot": slot, "project": project["project_path"], "command": "python3 -B verify.py",
                "exit": result.returncode, "output": result.stdout}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    selected = [p for p in PLAN["projects"] if not args.slots or p["slot"] in args.slots]
    if not selected or set(args.slots) - {p["slot"] for p in selected}:
        parser.error("unknown slot")
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        pending = {pool.submit(verify, p):p["slot"] for p in selected}
        for f in concurrent.futures.as_completed(pending):
            slot = pending[f]
            try:
                row = f.result()
            except Exception as problem:
                row = {"slot": slot, "exit": -1, "error": str(problem)}
            results.append(row)
            print(slot, row["exit"], flush=True)
    if args.output:
        args.output.write_text(json.dumps(sorted(results,key=lambda r:r["slot"]),ensure_ascii=False,indent=2)+"\n")
    return int(any(r["exit"] for r in results))

if __name__ == "__main__":
    raise SystemExit(main())
