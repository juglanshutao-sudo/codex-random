"""Extract the first meter for all 18 labs from the original NIST ASCII file."""
import csv
from pathlib import Path
import re
import sys

original = Path(__file__).with_name("MATTINGL.DAT").read_text(encoding="ascii")
rows = re.findall(r"^\s*(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+)\s*$", original, flags=re.M)
assert [int(lab) for _, _, lab in rows] == list(range(1, 19))
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["lab", "value"])
writer.writerows((lab, first_meter) for first_meter, _, lab in rows)
