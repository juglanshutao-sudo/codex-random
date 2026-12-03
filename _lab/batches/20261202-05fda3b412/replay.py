"""Replay the batch's project-level checks in disposable copies; keep source trees untouched."""
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import argparse, json, os, platform, shlex, shutil, subprocess

COMMANDS = {
    1: ["python -B -m unittest -v"], 2: ["python -B -m unittest -v"],
    3: ["python -B -m unittest discover -s tests -v"], 4: ["python -B -m unittest discover -s tests -v"],
    5: ["python -B -m unittest discover -s tests -v"], 6: ["python -B -m unittest discover -s tests -v"],
    7: ["python -B -m unittest -v"], 8: ["python -B -m unittest discover -s tests -v"],
    9: ["python -B -m unittest discover -s tests -v"], 10: ["python -B -m unittest discover -s tests -v"],
    11: ["node scripts/v0.cjs", "node scripts/check.cjs", "node scripts/trial.cjs"],
    12: ["node tests/spike.mjs", "node tests/paper.mjs", "node tests/check.mjs", "node tests/revision.mjs"],
    13: ["node tests/engine.test.js", "node tests/proof.test.js"],
    14: ["node tests/probe.js", "node tests/collection.js", "node tests/addresses.js"],
    15: ["node tests/check.js", "node tests/obstacles.js", "node verify.js examples/fish.json", "node verify.js examples/sail.json", "node verify.js examples/key.json"],
    16: ["python -B -m unittest discover -s tests -v"],
}
def replay(item):
    number, root = item
    project, = root.glob(f"*--05fda3--p{number:02}")
    commands = list(COMMANDS[number])
    if args.browser and 11 <= number <= 15:
        commands.append({11: "python -B scripts/browser.py", 13: "python -B tests/play.py"}.get(number, "python -B tests/browser.py"))
    result = {"project": project.name, "commands": []}
    with TemporaryDirectory(prefix=f"batch-p{number:02}-") as tmp:
        target = Path(tmp) / project.name
        shutil.copytree(project, target, ignore=shutil.ignore_patterns("__pycache__", ".git", ".pytest_cache"))
        for command in commands:
            proc = subprocess.run(shlex.split(command), cwd=target, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=360, env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1", "OPENBLAS_NUM_THREADS":"1", "OMP_NUM_THREADS":"1"})
            result["commands"].append({"command": command, "returncode": proc.returncode, "output": proc.stdout.strip()})
    return result
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--slots", type=int, nargs="+", default=list(COMMANDS))
    parser.add_argument("--browser", action="store_true", help="Also launch Chromium for the five browser-based games.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(replay, [(n, args.root.resolve()) for n in args.slots]))
    args.output.write_text(json.dumps({"python": platform.python_version(), "platform": platform.system()+" "+platform.machine(), "results": results}, ensure_ascii=False, indent=2)+"\n")
    failed = [(v["project"], c["command"]) for v in results for c in v["commands"] if c["returncode"]]
    print("projects", len(results), "commands", sum(len(v["commands"]) for v in results), "failed", failed)
    raise SystemExit(bool(failed))
