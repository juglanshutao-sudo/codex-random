"""Rebuild an unordered bout ledger from the published Pool 13 grid."""
import csv
from itertools import combinations
from pathlib import Path

dest = Path(__file__).resolve().parent
with (dest / "published.csv").open() as stream:
    rows = {r["seat"]: r for r in csv.DictReader(stream)}
with (dest / "roster.csv").open("w",newline="") as stream:
    out = csv.writer(stream,lineterminator="\n")
    out.writerow(["pool","seat","id","name"])
    for seat in rows:
        out.writerow(["P13",seat,"H"+seat,"第"+seat+"号"])
with (dest / "bouts.csv").open("w",newline="") as stream:
    out = csv.writer(stream,lineterminator="\n")
    out.writerow(["pool","left","right","left_score","right_score","winner","state"])
    for a,b in combinations(rows,2):
        ma, mb = rows[a][b], rows[b][a]
        assert (ma=="V") != (mb=="V")
        out.writerow(["P13","H"+a,"H"+b,5 if ma=="V" else int(ma),5 if mb=="V" else int(mb),
                      "H"+(a if ma=="V" else b),"FENCED"])
