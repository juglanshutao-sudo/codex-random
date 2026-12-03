"""Check all published example files through the public CLI and reopen their contents."""
import csv
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
examples = root / "examples"
for fmt, name in (("text", "night-desk.txt"), ("csv", "days.csv"), ("json", "night-desk.json")):
    result = subprocess.run([sys.executable, str(root / "clock_fold.py"), str(examples / "night-desk.org"),
                             "--tz", "America/New_York", "--format", fmt], check=True, capture_output=True)
    assert result.stdout == (examples / name).read_bytes(), f"{name} is stale"
with (examples / "days.csv").open(encoding="utf-8", newline="") as handle:
    rows = list(csv.DictReader(handle))
report = json.loads((examples / "night-desk.json").read_text(encoding="utf-8"))
assert sum(int(day["worked"]) for day in rows) == report["totals"]["worked"] == 270
assert [d["line"] for d in report["diagnostics"]] == [15, 17]
print("Three outputs reproduced byte-for-byte. Reopened 2 days, 270 worked minutes and 2 diagnostics.")

reviewed = subprocess.run([sys.executable, str(root / "clock_fold.py"), str(examples / "lord-howe.org"),
                           "--tz", "Australia/Lord_Howe", "--format", "json", "--choices",
                           str(examples / "lord-howe.choices.json")], check=True, capture_output=True)
assert reviewed.stdout == (examples / "lord-howe.audit.json").read_bytes()
mixed = json.loads(reviewed.stdout)
assert mixed["totals"] == dict(worked=150, logged=210, exclusive=100, contested=50, excess=60)
assert [(e["line"], e["fold_choices"]) for e in mixed["entries"] if "fold_choices" in e] == [
    (4, {"start": "earlier"}), (6, {"start": "later"}),
]
print("Lord Howe saved decisions reproduced all five totals and both source-line explanations.")
