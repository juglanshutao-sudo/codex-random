"""Transform published table 1, then construct two contrasting scenario cards."""
import csv
from pathlib import Path

base = Path(__file__).resolve().parent


def save(name, header, rows):
    with (base/name).open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


with (base/"table1.csv").open(encoding="utf-8") as src:
    table = list(csv.DictReader(src))
save("course.csv", "hole par si target",
     ((r["hole"], r["par"], r["si"], "") for r in table))

cards = []
for row in table:
    hole = int(row["hole"])
    score = row["strokes"] if row["strokes"] != "0" else "PU"
    cards.append(("Table1", "9", "returned", hole, score, row["points"]))
    # Club simulations: one plus player mistook SI 17 for a scratch hole;
    # at the 18th the returned card legitimately has no score.
    claimed = "2" if hole == 7 else ""
    cards.append(("Club-Plus", "+2", "returned", hole, "" if hole == 18 else row["par"], claimed))
    if hole < 18:
        raw = {15: "PU", 16: "", 17: ""}.get(hole, str(int(row["par"]) + 1))
        cards.append(("Club-27", "27", "open", hole, raw, ""))
save("cards.csv", "player handicap phase hole score reported", cards)
