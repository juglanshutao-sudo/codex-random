"""Run from the project root; independent audit of the exported force study."""
import csv
from decimal import Decimal
from pathlib import Path

rows = list(csv.DictReader((Path("evidence") / "joint-forces.csv").open()))
assert len(rows) == 9
for row in rows:
    mass, moment, left, right = [int(row[key]) for key in (
        "load_kg", "moment_kg_cm", "left_cm", "right_cm")]
    moments = (moment - left * mass, right * mass - moment)
    assert moments == (int(row["left_torque_kg_cm"]), int(row["right_torque_kg_cm"]))
    distance = Decimal(min(moments)) / mass
    assert abs(distance - Decimal(row["margin_cm"])) < Decimal("1e-12")
    assert (min(moments) >= 0 and left < right) == (row["joint_stable"] == "true")
failed = [(r["lift"],r["joint"]) for r in rows if r["joint_stable"] == "false"]
assert failed == [("2","J3")]
assert rows[-1]["joint_stable"] == "true" and Decimal(rows[-1]["margin_cm"]) == 0
print("Nine force rows agree with exact endpoint moments; only lift 2 J3 fails, J4 is neutral.")
