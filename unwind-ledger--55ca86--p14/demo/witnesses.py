"""Print the replay recipe and run each executable evidence path."""
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
for sample in ("retry-leak", "join", "conservative"):
    name = f"examples/{sample}.asm"
    output = subprocess.run([sys.executable, "-B", "ledger.py", "witness", name], cwd=ROOT,
                            capture_output=True, text=True)
    assert output.returncode == 1
    report = json.loads(output.stdout)
    print(f"{name}  {report['diagnostic']['code']}")
    for w in report["witnesses"]:
        print(f"  {w['role']}: {w['outcome']}")
        if w["outcome"] == "infeasible-path":
            c = w["branch_conflict"]
            print(f"    pc {c['pc']}: expected {c['required']}, computed {c['computed']}")
            continue
        assert w["outcome"] == "replayed"
        command = w["replay"]
        print(f"    {shlex.join(command)}")
        actual = subprocess.run([sys.executable, "-B", *command[1:]], cwd=ROOT,
                                capture_output=True, text=True)
        r = json.loads(actual.stdout)
        assert r["status"] == w["run_status"]
        print(f"    {r['status']} | {r['reason']} | releases={r['releases']}")
