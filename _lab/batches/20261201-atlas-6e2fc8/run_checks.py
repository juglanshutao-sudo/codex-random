"""Exercise the 16 independent project trees without modifying their saved evidence."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
COMMANDS = [
    ["verify.py", "verify_shift.py", "ordered_lot.py"],
    ["-m unittest discover -v"],
    ["-m unittest discover -v", "compare_scipy.py"],
    ["verify.py", "tie_paths.py verify", "sensitivity.py"],
    ["-m unittest discover -s tests -v", "relay.py extract examples/river/issue.xml ferry --out fresh-output"],
    ["verify.py", "splice.py examples/harbour.json new-collation"],
    ["-m unittest discover -s tests -v", "ramp_porter.py examples/quayside.ggr fresh-print"],
    ["-m unittest discover -s tests -v"],
    ["tools/verify_print.py", "tools/browser_check.py"],
    ["verify.py", "verify_publish.py", "verify_rehearsal.py"],
    ["tests/oracle.py", "tests/strategy.py", "tests/browser.py", "verify.py evidence/served-ticket.json"],
    ["-m unittest discover -s tests -v", "inventory.py verify room.json edition/right.json"],
    ["-m unittest discover -v", "press.py unpack examples/ticket.ipr decoded.raw"],
    ["-m unittest discover -s tests -v", "sprig.py examples/salt-orchard.sprig fresh-edition --seeds 23,41"],
    ["-m unittest discover -v", "mint.py query examples/parcels.json 43 44"],
    ["-m unittest discover -s tests -v", "rebuild.py build -f example/build.json"],
]


def exercise(pair):
    claim, commands = pair
    with TemporaryDirectory(prefix="atlas-" + claim["slot"] + "-") as t:
        path = Path(t) / claim["project_path"]
        shutil.copytree(ROOT / path.name, path, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        runs = []
        for command in commands:
            args = [sys.executable, "-B", *command.split()]
            result = subprocess.run(args, cwd=path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, text=True)
            runs.append({"python_args": command, "exit": result.returncode, "output": result.stdout[-2200:]})
            if result.returncode != 0:
                break
        return {"slot": claim["slot"], "path": path.name, "checks": runs}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--slots", nargs="+", help="Restrict run to specified P01..P16 slots")
    p.add_argument("--out", type=Path, help="Save per-command output as JSON")
    a = p.parse_args()
    claims = json.loads((BATCH/"charter.json").read_text())["primary"]
    tasks = [(c,k) for c,k in zip(claims, COMMANDS) if not a.slots or c["slot"] in a.slots]
    if not tasks or (a.slots and len(tasks) != len(set(a.slots))):
        p.error("Unknown slot")
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        results = list(pool.map(exercise,tasks))
    if a.out:
        a.out.write_text(json.dumps(results, ensure_ascii=False, indent=2)+"\n")
    for r in results:
        print(r["slot"], [(i["python_args"],i["exit"]) for i in r["checks"]], flush=True)
    sys.exit(any(i["exit"] for r in results for i in r["checks"]))
