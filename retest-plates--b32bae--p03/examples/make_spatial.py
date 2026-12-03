"""Emit all 48 cyclic shifts of each fixed arrangement. Duplicates carry weight."""
import csv
import sys

out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["series", "shift", "defect_mask_hex"])
for name, offsets in [("adjacent", (0, 1, 2)), ("spaced", (0, 16, 32))]:
    for shift in range(48):
        mask = sum(1 << (47 - (shift + pos) % 48) for pos in offsets)
        out.writerow([name, shift, format(mask, "012x")])
