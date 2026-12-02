"""Check the published sample from its PDF letters and counts using Poppler."""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
draft = json.loads((root/"examples/tideglass.json").read_text())
sheet = root/"examples/tideglass/sheet.pdf"
text = subprocess.check_output(["pdftotext", "-layout", str(sheet), "-"], text=True)
strand = []
for page_number, page in enumerate(text.split("\f"), 1):
    if not page.strip():
        continue
    runs = re.findall(r"\b([A-Z])\s+x(\d+)\b", page)
    letters = "".join(code*int(count) for code, count in runs)
    print(f"page {page_number}: {len(letters)} beads in {len(runs)} printed chips")
    strand.extend(letters)

width = draft["around"]
rows = draft["rows"] * draft["copies"]
assert len(strand) == width * len(rows), "wrong count on sheet"
sign = {"east": 1, "west": -1}[draft["travel"]]
for r, row in enumerate(rows):
    angular_start = draft["start_column"] - 1 - sign*r/2
    left_cell = int(angular_start // 1)
    for column, expected in enumerate(row):
        steps_from_start = ((column-left_cell)*sign) % width
        needle_index = len(strand) - 1 - (r*width + steps_from_start)
        assert strand[needle_index] == expected, (r+1, column+1, needle_index+1)
print(f"All {len(strand)} PDF-derived positions agree with the original chart across {len(rows)} rounds.")
print("Color totals:", dict(sorted(Counter(strand).items())))
