"""Feasibility replay at the first B-2H tie from published U1488 tables."""
from decimal import Decimal as D

# 2H section 2 starts 2.40 m CSF-A (T22 top: 3.52 - 1.12).
top, bottom = D("3.40"), D("3.50")  # invented 10 cm specimen
for edition, offset, splice_top in [
    ("shipboard", D("2.84"), D("3.52")),
    ("revised", D("2.91"), D("3.45")),
]:
    kept = max(D(0), bottom - max(top, splice_top))
    fraction = kept / (bottom - top)
    print(edition, top + offset, bottom + offset, fraction)
    assert fraction == {"shipboard": D(0), "revised": D("0.5")}[edition]
