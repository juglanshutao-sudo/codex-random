"""Run release smoke checks in private copies of the project directories."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]
COMMANDS = [
    ["python -m unittest -v", "python afterimage.py solve example.json"],
    ["python -m unittest -v", "python skew.py study --out regenerated"],
    ["python -m unittest -v", "python study.py run regenerated"],
    ["python -m unittest -v", "python slot_census.py experiment regenerated", "python sensitivity.py heldout"],
    ["python example.py", "python packing_check.py"],
    ["python -m unittest -v", "python test_join.py", "python verify.py --real"],
    ["python -m unittest -v", "python course_crate.py samples/museum.zip", "python evidence/v2_source_probe.py", "python evidence/v3_probe.py --deep"],
    ["python -m unittest -v", "python oracle.py", "python evidence/budget_check.py"],
    ["node tools/check.mjs", "python tools/browser_check.py"],
    ["node test.cjs", "python verify_ui.py"],
    ["node tools/core-check.cjs", "python tools/check-audio.py", "node tools/check-stems.cjs", "python tools/browser-check.py"],
    ["python verify.py", "python score_check.py"],
    ["python -m unittest -v", "python oracle.py", "python evidence/archive_scale.py"],
    ["python -m unittest -v", "python oracle.py", "python scale_probe.py"],
    ["python -m unittest -v", "python oracle.py"],
    ["python -m unittest -v", "python witness.py run examples/settlement.dw", "python rounding_check.py"],
]


def verify(slot):
    start = time.monotonic()
    matches = list(ROOT.glob(f"*--7c41--p{slot:02d}"))
    if len(matches) != 1:
        raise ValueError(f"Expected one project directory for P{slot:02d}")
    commands = []
    with tempfile.TemporaryDirectory(prefix=f"7c41-p{slot:02d}-") as temp:
        working = Path(temp) / matches[0].name
        shutil.copytree(matches[0], working, ignore=shutil.ignore_patterns("__pycache__"))
        for line in COMMANDS[slot - 1]:
            args = shlex.split(line)
            if args[0] == "python":
                args[0] = sys.executable
            result = subprocess.run(args, cwd=working, capture_output=True, text=True,
                                    env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            record = {"command": line, "exit": result.returncode}
            if result.returncode:
                record["failure"] = (result.stdout + result.stderr)[-3000:]
            commands.append(record)
            if result.returncode:
                break
    return {"slot": f"P{slot:02d}", "path": matches[0].name,
            "seconds": round(time.monotonic() - start, 2), "checks": commands}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", type=int, nargs="*", choices=range(1, 17))
    parser.add_argument("--jobs", type=int, choices=range(1, 7), default=3)
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(verify, args.slots or range(1, 17)))
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    sys.exit(any(check["exit"] for row in rows for check in row["checks"]))
