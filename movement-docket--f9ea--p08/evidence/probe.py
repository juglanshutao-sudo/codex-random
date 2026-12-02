"""V0. Check deal vs physical box identity using the actual guide-card numbers."""
import csv
from collections import defaultdict
from pathlib import Path

with (Path(__file__).resolve().parents[1] / "examples/howell.csv").open() as f:
    guide = list(csv.DictReader(f))


def probe(rows):
    exposure = defaultdict(list)
    demand = defaultdict(list)
    for row in rows:
        first, last = map(int, row["boards"].split("-"))
        for board in range(first, last + 1):
            site = (int(row["round"]), row["table"])
            for pair in (row["ns"], row["ew"]):
                exposure[pair, board].append(site)
            demand[site[0], row["copy"], board].append(site[1])
    duplicates = [key for key, sites in exposure.items() if len(sites) > 1]
    concurrent = [key for key, tables in demand.items() if len(tables) > 1]
    return duplicates, concurrent


dupes, concurrent = probe(guide)
assert not dupes and concurrent == [(5, "main", b) for b in range(21, 26)]
print("Published guide: 0 pair/deal repeats; 5 shared physical boards, all in round 5.")
guide[4] = {**guide[4], "boards": "6-10", "copy": "spare"}
dupes, concurrent = probe(guide)
assert len(dupes) == 10 and all(r == 5 for r, _, _ in concurrent)
print("Altered round 2, table 2 with spare boxes: 10 pair/deal repeats, no new physical clash.")
