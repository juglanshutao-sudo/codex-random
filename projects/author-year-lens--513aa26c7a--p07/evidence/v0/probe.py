"""Stage-zero probe for a single personal author, one-word given names, one year."""
import json
from pathlib import Path

rows = json.loads(Path(__file__).with_name("input.json").read_text())
for row in rows:
    author = row["author"][0]
    year = str(row["issued"]["date-parts"][0][0])
    family = author["family"]
    peers = [r["author"][0]["given"] for r in rows
             if r["author"][0]["family"] == family and r["issued"] == row["issued"]]
    label = family
    if len(set(peers)) > 1:
        given = author["given"]
        clashes = {p for p in peers if p[0] == given[0]}
        label = (given if len(clashes) > 1 else given[0] + ".") + " " + family
    print(row["id"], family + " " + year, label + " " + year, sep="\t")
