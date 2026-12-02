"""Rebuild current results, all four images and exact persistence evidence."""
from datetime import datetime, timezone
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
cli = [sys.executable,"-m","wrench_fixture"]
commands = [
    [sys.executable,"tools/v0_probe.py"],
    [sys.executable,"-m","unittest","discover","-s","tests","-v"],
    cli+["analyze","examples/bench_fixture.json","--out","demo","--case","drilling"],
    cli+["analyze","demo/design.resolved.json","--out","evidence/reopened","--case","drilling","--no-render"],
    cli+["analyze","examples/opposed_jaws.json","--out","evidence/opposed-jaws","--case","lever_overload"],
    cli+["analyze","examples/single_contact.json","--out","evidence/single-contact","--no-render"],
    cli+["edit","examples/bench_fixture.json","--out","examples/low_friction.json","--name","Reduced-friction jaws","--mu","left_jaw=0.2","--mu","right_jaw=0.2"],
    cli+["edit","examples/bench_fixture.json","--out","examples/support_missing.json","--name","Left support unavailable","--disable","support_A"],
    cli+["compare","examples/bench_fixture.json","examples/low_friction.json","examples/support_missing.json","--out","demo/comparison"],
    cli+["scan","examples/opposed_jaws.json","--case","lift","--parameter","mu","--contact","left","--values","0,0.1,0.2,0.25,0.3,0.5,0.75,1","--out","demo/friction-scan"],
    cli+["scan","examples/bench_fixture.json","--case","drilling","--parameter","load","--values","0,0.5,1,1.5,1.7,1.8,2","--out","evidence/load-scan","--no-render"],
]
record = {"started_utc":datetime.now(timezone.utc).isoformat(),"phase":"new post-replacement execution","commands":[]}
output = ROOT/"evidence/reproduce.json"
for command in commands:
    result = subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=60)
    visible = ["python",*command[1:]]
    record["commands"].append({"command":visible,"exit_code":result.returncode,"stdout":result.stdout,"stderr":result.stderr})
    print(" ".join(visible),"=>",result.returncode,flush=True)
    if command[1:3] == ["-m","unittest"]:
        (ROOT/"evidence/v1-tests.txt").write_text(result.stdout+result.stderr,encoding="utf-8")
        count = re.search(r"Ran (\d+) tests",result.stderr)
        record["tests_run"] = int(count.group(1)) if count else None
    output.write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
    if result.returncode:
        print(result.stdout,result.stderr,file=sys.stderr)
        raise SystemExit(result.returncode)
first = json.loads((ROOT/"demo/report.json").read_text())
second = json.loads((ROOT/"evidence/reopened/report.json").read_text())
assert first == second,"saved design reopening changed the complete analysis"
record.update(completed_utc=datetime.now(timezone.utc).isoformat(),saved_reopened_report_equal=True,
              design_sha256=first["design_sha256"],cli_workflows=9)
output.write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
print(f"Completed: {record['tests_run']} tests, nine CLI workflows, full reopened report equality.")
