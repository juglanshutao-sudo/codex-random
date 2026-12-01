"""Reproduce three deliberately different exports of the CC0 penguin observations."""
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "upstream.csv"
assert hashlib.sha256(DATA.read_bytes()).hexdigest() == (
    "f204db2c753b0937caac3cb35258562c14f073e4bbc76be24b4c51ce22767a93")
with DATA.open(encoding="utf-8", newline="") as source:
    reader = csv.DictReader(source)
    fields = list(reader.fieldnames)
    records = list(reader)

sources = []
for year, ext, delimiter, encoding, ending in [
        ("2007", "csv", ",", "utf-8-sig", "\r\n"),
        ("2008", "tsv", "\t", "utf-8", "\n"),
        ("2009", "txt", ";", "latin-1", "\r")]:
    order = fields if year == "2007" else list(reversed(fields))
    labels = {"bill_length_mm": "Culmen length (mm)", "body_mass_g": "Body mass (g)",
              "year": "Année", "island": "Localité"} if year != "2007" else {}
    headers = [labels.get(x, x) for x in order]
    file = HERE / f"season-{year}.{ext}"
    with file.open("w", encoding=encoding, newline="") as f:
        writer = csv.writer(f, delimiter=delimiter, lineterminator=ending,
                            quoting=csv.QUOTE_ALL if year == "2008" else csv.QUOTE_MINIMAL)
        writer.writerow(headers)
        writer.writerows([[r[k] for k in order] for r in records if r["year"] == year])
    mapping = dict(zip(headers, order))
    if year == "2008":
        mapping["sex"] = None   # source-only column for this demonstration
    sources.append(dict(id=year, path=file.name, delimiter=delimiter, encoding=encoding, map=mapping))
(HERE / "mapping.json").write_text(json.dumps(dict(fields=fields, sources=sources),
                                    ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
