"""Rebuild compact evidence with explicitly expected exit codes."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
EVIDENCE.mkdir(exist_ok=True)
COMMANDS = []


def run(arguments, expected=0, save=None):
    actual = [sys.executable, *arguments]
    result = subprocess.run(actual, cwd=ROOT, capture_output=True, text=True,
                            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, timeout=60)
    COMMANDS.append({"command": ["python3", *arguments], "exit_code": result.returncode,
                     "expected_exit_code": expected})
    if save:
        (EVIDENCE / save).write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode != expected:
        raise RuntimeError(f"unexpected exit for {arguments}: {result.returncode}\n{result.stdout}\n{result.stderr}")
    return result


def main():
    run(["-m", "unittest", "discover", "-s", "tests", "-v"], save="unittest.txt")
    run(["experiments/probe_v0.py"], 1, "v0-failure.txt")
    run(["scripts/check_install.py"], save="install-check-output.txt")
    cases = [
        ("last-use-nll", "last_use", [], 0),
        ("last-use-lexical", "last_use", ["--lifetime", "lexical"], 1),
        ("borrow-conflict", "borrow_conflict", [], 1),
        ("may-only", "may_only", [], 1),
        ("loop-conflict", "loop_conflict", [], 1),
        ("safe-cycle", "safe_cycle", [], 0),
        ("budget-exhausted", "safe_cycle", ["--max-steps", "1"], 3),
        ("move-error", "move_error", [], 1),
        ("drop-order", "drop_order", [], 1),
        ("user-template", "user_template", [], 0),
    ]
    summary = []
    for name, source, flags, code in cases:
        command = ["-m", "borrow_lens", "analyze", f"examples/{source}.own", *flags]
        run([*command, "--details"], code, f"{name}.txt")
        result = run([*command, "--format", "json"], code, f"{name}.json")
        report = json.loads(result.stdout)
        summary.append({"case": name, "source": f"examples/{source}.own", "status": report["status"],
                        "exit_code": code, **report["summary"],
                        "states_executed": report["concrete"]["states_executed"],
                        "closed_cycles": report["concrete"]["closed_cycles"]})
    run(["-m", "borrow_lens", "analyze", "examples/loop_conflict.own", "--format", "json",
         "--output", "evidence/exported-report.json", "--dot", "evidence/loop-conflict.dot",
         "--witness-dir", "evidence/witnesses", "--force"], 1)
    run(["-m", "borrow_lens", "replay", "examples/loop_conflict.own", "evidence/witnesses/W001.json",
         "--format", "json"], save="replayed.json")
    graphviz = {"available": bool(shutil.which("dot")), "rendered": False}
    if graphviz["available"]:
        command = ["dot", "-Tpng", "evidence/loop-conflict.dot", "-o", "evidence/loop-conflict.png"]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=30)
        COMMANDS.append({"command": command, "exit_code": result.returncode, "expected_exit_code": 0})
        if result.returncode:
            raise RuntimeError(result.stderr)
        graphviz["rendered"] = True
    (EVIDENCE / "summary.json").write_text(json.dumps({"schema": "borrow-lens-evidence/v1",
        "python": sys.version.split()[0], "cases": summary, "graphviz": graphviz,
        "test_protocol": "33 unittest methods; 180 fixed-seed generated CFGs checked in NLL and lexical modes",
        "independent_review": "pending"}, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    (EVIDENCE / "commands.json").write_text(json.dumps(COMMANDS, indent=2) + "\n")
    print(f"Rebuilt {len(cases)} cases, replay evidence, tests and optional Graphviz render.")


if __name__ == "__main__":
    main()
