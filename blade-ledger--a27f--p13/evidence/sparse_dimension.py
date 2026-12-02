"""Reproducible example that formerly exceeded the eight-dimensional oracle."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blade_ledger import run


metric = [1]*512
metric[510] = -1
sheet = {"signature":metric, "steps":[{"id":"x","value":"e2^e511 + 1/3*e512"},
                                      {"id":"square","op":"gp","args":["x","x"]}]}
report = run(sheet, trace=True, verify=True)
summary = {"input":sheet["steps"][0]["value"], "result":report["steps"][-1]["result"],
           "verification":report["matrix_check"], "contributions":len(report["steps"][-1]["ledger"])}
assert summary["result"] == "10/9 + 2/3*e2^e511^e512"
print(json.dumps(summary,indent=2))
