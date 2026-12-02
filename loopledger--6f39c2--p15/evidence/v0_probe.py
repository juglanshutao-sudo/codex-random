"""Bounded hand fixture for numeric alignment and loop multiplicity (stdlib)."""
from decimal import Decimal

cases = [(3, 1, "2", True), (1, 3, "-2", True), (3, 1, "-2", False),
         (-1, -2, "1", True), (0, 0, "0.25", False)]
for front, back, racking, expected in cases:
    actual = front - back == Decimal(racking)
    assert actual == expected
    print(f"f{front} b{back} rack {racking}: aligned={actual}")

needles = {"f3": [1, 2], "b1": [3]}
needles["b1"].extend(needles.pop("f3"))
parents = list(needles["b1"])
needles["b1"] = [4]
assert parents == [3, 1, 2] and needles == {"b1": [4]}
print("transfer onto held loop then knit: parents=[3,1,2]; held=4")
print("single-occupancy alternative retains only one parent; expected 3")
