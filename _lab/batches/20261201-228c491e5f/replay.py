"""Run the batch's local test suites and product entry points in disposable copies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEMOS = [
    "spheres.py infer evidence/profiles.csv --small 1 --large 2",
    "cable.py infer --span 100 --weight 12 --sag 10 --error 0.1",
    "detour.py route examples/wall.txt --start 2,0 --goal 6,0 --budget 4",
    "relax.py fit examples/hold.csv --strain 0.01 --duration 1.26 --taus 0.3 2",
    "punch_desk.py card examples/club-night --bib 001",
    "spoke_order.py remeasure examples/rear.json examples/stock.csv",
    "wing_preset.py packet examples/dress-3.json --sheet reset -o curtain.html",
    "examples/demo.py citrus-demo",
    "rehearse.py --order TTT --miss 1:paper,2:both,3:cup",
    None,
    "play.py replay examples/03-lost-majority.json --coach",
    None,
    "mro_loom.py diff examples/stream.json examples/reordered.json Writer --method write",
    "roll_inspect.py examples/lot.json examples/defects.csv --contract examples/contract.json --out packet-check",
    "span_micrometer.py inspect examples/pinion.json examples/diagnostic-readings.csv",
    "bench.py examples/basins.json",
]


def verify(record):
    number = int(record["slot"][1:])
    source = ROOT / record["project_path"]
    python = [sys.executable, "-B"]
    demo = DEMOS[number - 1]
    if number == 9:
        checks = [python + ["tools/check.py"]]
    elif number == 10:
        checks = [["node", "tests/v0.cjs"], ["node", "tests/engine.cjs"]]
    elif number == 12:
        checks = [python + [script] for script in ("tools/verify.py", "tools/verify_reading.py", "tools/calibration.py")]
    else:
        tests = ["discover", "-s", "tests"] if (source / "tests").is_dir() else ["discover"]
        checks = [python + ["-m", "unittest", *tests, "-q"]]
    if demo:
        checks.append(python + shlex.split(demo))
    with tempfile.TemporaryDirectory() as temp:
        project = Path(temp) / source.name
        shutil.copytree(source, project, ignore=shutil.ignore_patterns("__pycache__", ".venv", "node_modules"))
        results = []
        for command in checks:
            process = subprocess.run(command, cwd=project, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            label = shlex.join(["python" if arg == sys.executable else arg for arg in command])
            if process.returncode:
                raise RuntimeError(f"{record['slot']} {label}\n{process.stdout[-4000:]}")
            detail = next((line for line in process.stdout.splitlines() if line.startswith("Ran ") or line.endswith("tests passed")), "")
            results.append({"command": label, "exit": process.returncode, "test_summary": detail})
        return {"slot": record["slot"], "commands": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="e.g. P02 P13 (default: all sixteen)")
    args = parser.parse_args()
    records = json.loads((HERE / "registration.json").read_text())["records"]
    valid = {record["slot"] for record in records}
    if set(args.slots) - valid:
        parser.error("Unknown slot")
    selected = [record for record in records if not args.slots or record["slot"] in args.slots]
    with ThreadPoolExecutor(max_workers=3) as pool:
        print(json.dumps(list(pool.map(verify, selected)), indent=2, ensure_ascii=False))
