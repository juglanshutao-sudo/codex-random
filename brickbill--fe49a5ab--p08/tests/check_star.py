"""A fixture-specific enumerating cross-check, independent of the bill graph implementation."""
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT/"examples/10030-1.mpd"
assert sha256(source.read_bytes()).hexdigest()=="64b86baafbc4b5b1c1026017f354eaf4107fd255e07010c46f3921a05ddbdd19"
sections = {}
for line in source.read_text().splitlines():
    if line.startswith("0 FILE "):
        name = line[7:].lower()
        sections[name] = []
    if line.startswith("1 "):
        words = line.split(maxsplit=14)
        sections[name].append((words[1], words[-1].lower()))
leaves = Counter()
stack = [(next(iter(sections)),None)]
assemblies = 0
while stack:
    parent, inherited = stack.pop()
    for local, child in sections[parent]:
        color = inherited if local == "16" else local
        if child in sections:
            assemblies += 1
            stack.append((child,color))
        else:
            assert child.endswith(".dat") and color is not None
            leaves[(child,color)] += 1
with (ROOT/"evidence/star-destroyer.csv").open() as f:
    rows = {(r["part"],r["color"]):int(r["required"]) for r in csv.DictReader(f)}
assert leaves == rows
print("source_sha256",sha256(source.read_bytes()).hexdigest())
print("FILE blocks",len(sections),"expanded submodel instances", assemblies)
print("part/color rows",len(rows),"physical references",sum(rows.values()))
print("all rows agree with explicit fixture-specific traversal")
