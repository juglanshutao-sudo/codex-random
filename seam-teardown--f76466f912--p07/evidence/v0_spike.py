"""One point and one wrong-method observation; synthetic readings."""
from decimal import Decimal as D
raw = {"BH": D("0.079"), "CH": D("0.077"), "T": D("0.010"), "W": D("0.115")}
overlap = raw["BH"] + raw["CH"] + raw["T"] - raw["W"]
print("A@60° calculated overlap", overlap, "in =", overlap * D("25.4"), "mm")
print("B@45° optical:", "MISSING" if "optical" not in raw else raw["optical"])
assert overlap == D("0.051")
