"""Independent fixed-column oracle for the I09N 2025 excerpt."""
from collections import Counter
from pathlib import Path

rows = (Path(__file__).resolve().parents[1] / "examples/i09n-start.csv").read_text().splitlines()
assert len(rows) == 192 and rows[-1] == "END_DATA"
names = rows[81].split(",")
assert names[15] == "CTDTMP_FLAG_W" and names[16] == "CTDSAL"
cells = [[v.strip() for v in line.split(",")] for line in rows[83:-1]]
facts = [
    (row[2], row[19], row[18] == "-999")
    for row in cells
]
print("schema line 82, units line 83, first closure line 84")
print("sample row 84", "STNNBR", cells[0][2], "SAMPNO", cells[0][4], "CTDTMP", cells[0][14:16], "SALNTY", cells[0][18:20])
print("station/bottle salinity flag/fill counts", sorted(Counter(facts).items()))
assert Counter(facts) == {("901","9",True):36,("1","2",False):36,("2","2",False):35,("2","3",False):1}
