"""Small feasibility check against independently executed full and retained runs."""
from pathlib import Path
import json

reports = Path(__file__).resolve().parents[1] / "examples/reports"
full, retained = (json.loads((reports / (name + ".json")).read_bytes())["files"]["tariff.py"]
                  for name in ("full", "retained"))
removed = {"test_tariff.py::test_rate[night]|run", "test_tariff.py::test_rate[storm]|run"}
expected = sorted(set(retained["missing_lines"]) - set(full["missing_lines"]))
predicted = sorted(int(line) for line, names in full["contexts"].items()
                   if set(names) <= removed and int(line) not in full["excluded_lines"])
print(f"Observed new missing lines: {expected}\nPredicted last-witness losses: {predicted}")
assert predicted == expected == [4, 6]
