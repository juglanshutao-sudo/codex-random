"""Executable V0 counterexample. Run from the project directory."""
import json
from pathlib import Path
from weir import analyze

case = json.loads(Path("examples/on-call.json").read_text())
run = analyze(case)
assert run["invariant"]["sum"] == 0 and not run["matching_serial_orders"]
assert all(s["invariant"]["sum"] == 1 for s in run["serial"])
for row in [run] + run["serial"]:
    order = row.get("order", ["interleaved"])
    print(order, row["final"], row["observations"])

case["transactions"]["Ben"][1]["write"] = "ada"
run = analyze(case)
assert run["status"]["Ben"] == "aborted"
assert run["trace"][-1]["conflicts"]["ada"]["writer"] == "Ada"
print("same-key mutation", run["trace"][-1])
