"""Reproduce every reviewer condition through the public scan CLI."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
v1 = json.loads((ROOT/"evidence/v1-review-reproduction.json").read_text())
extra = [dict(case="default",args=["--count","48","--reps","1"]),
         dict(case="offset_2^40",args=["--offset",str(2**40),"--count","48","--reps","1"])]
reports = {}
for row in v1+extra:
    cmd = [sys.executable,"-B",str(ROOT/"incircle.py"),"scan",*row["args"]]
    group = json.loads(subprocess.check_output(cmd))["groups"]
    if "groups" in row:
        for k, old in row["groups"].items():
            for name in ("truth_labels","exact_cases","baseline_errors","filtered_errors"):
                assert group[k][name] == old[name], (row["case"],k,name)
    assert not any(v["filtered_errors"] for v in group.values())
    ring, line, local = (group[k] for k in ("ring","line","local-before-offset"))
    reports[row["case"]] = dict(args=row["args"], ring=ring["template"], line=line["template"],
                                same_world_bits=local["same_world_bits"],
                                nonzero_local_steps_lost=local["nonzero_local_steps_lost"],
                                filtered_errors=sum(v["filtered_errors"] for v in group.values()))
assert reports["default"]["ring"]["label_changed_cases"] == 0
assert reports["offset_2^40"]["ring"]["coordinate_changed_cases"] == 0
assert reports["offset_2^40"]["nonzero_local_steps_lost"] == 48
assert reports["literature_2^53"]["ring"]["label_changed_cases"] == 47
assert reports["literature_2^53"]["line"]["label_transitions"] == {"degenerate->inside":48}
assert reports["repro_2^53"]["ring"]["label_changed_cases"] == 23
assert reports["repro_2^53"]["line"]["label_changed_cases"] == 24
assert reports["method_zero"]["same_world_bits"] == 6
assert reports["method_zero"]["nonzero_local_steps_lost"] == 0
assert reports["method_positive"]["nonzero_local_steps_lost"] == 40
print(json.dumps(reports,indent=2))
