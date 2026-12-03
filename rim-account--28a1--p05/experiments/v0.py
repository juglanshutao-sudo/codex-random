"""独立的风险试验；输入为三个等重批次。"""
import csv
from decimal import Decimal
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "examples/handcheck.csv"
with path.open(encoding="utf-8", newline="") as file:
    rows = list(csv.DictReader(file))

known = [row for row in rows if row["rim_status"] == "measured"]
unknown = [row["batch_id"] for row in rows if row["rim_status"] == "unmeasurable"]
assert all(row["rim_pct"].endswith("%") for row in known)
total = sum(Decimal(row["rim_pct"][:-1]) / 100 for row in known)
weight = sum(Decimal(row["weight_g"]) for row in rows)
print(f"记录 {len(rows)}；已测 {len(known)}；已测 EVE {total}；批次总重 {weight} g；不可测 {unknown}")
print(f"T1 占全场已测 EVE 的 {Decimal('0.25') / total:.2%}，占全场重量的 {Decimal(10) / weight:.2%}")
assert total == Decimal("0.75") and unknown == ["T3"] and weight == 30
print("PASS")
