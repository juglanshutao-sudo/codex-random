"""Independently check the excerpt against a local copy of the pinned XLSX."""
from decimal import Decimal
import csv
import hashlib
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

def check(path):
    fingerprint = hashlib.sha256(path.read_bytes()).hexdigest()
    if fingerprint != "f4713b7a4bdf718500b415ca8e0b55b624af1211daeb286a1703b07776003764":
        raise ValueError("different workbook edition")
    n = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with ZipFile(path) as z:
        strings = ["".join(el.itertext()) for el in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        doc = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    coords = {}
    for cell in doc.iter(n+"c"):
        raw = cell.findtext(n+"v")
        if raw is not None:
            coords[cell.get("r")] = strings[int(raw)] if cell.get("t") == "s" else raw
    keys = {v:k for k,v in coords.items() if k.startswith("A") and k[1:].isdigit()}
    heads = {v:k[:-1] for k,v in coords.items() if re.fullmatch(r"[A-Z]+1",k)}
    with Path(__file__).with_name("excerpt.csv").open() as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        address = heads[row["vintage_quarter"]] + keys[row["observation_quarter"]][1:]
        actual, expected = coords[address], row["level"]
        if actual != expected and (expected=="#N/A" or Decimal(actual)!=Decimal(expected)):
            raise ValueError(f"{address}: expected {expected}, got {actual}")
        print(f"ROUTPUT!{address}  {row['observation_quarter']}  {row['vintage_quarter']}  {expected}")
    print(f"Verified {len(rows)} excerpt cells; workbook sha256 {fingerprint}")

if __name__ == "__main__":
    check(Path(sys.argv[1]))
