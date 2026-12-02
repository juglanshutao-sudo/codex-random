"""Build a discrete throw profile from a player's own recorded aim/landing pairs."""
import csv
from collections import Counter, defaultdict
from board import AIMS, HITS, Model


def read_training(path, name):
    counts = defaultdict(Counter)
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["aim", "hit"]:
            raise ValueError("practice CSV needs exactly two columns: aim,hit")
        for line in reader:
            if None in line or None in line.values():
                raise ValueError(f"CSV row {reader.line_num}: expected one aim and one hit")
            aim, hit = (line[key].strip().upper() for key in ("aim", "hit"))
            if aim not in AIMS or hit not in HITS:
                raise ValueError(f"CSV row {reader.line_num}: unknown aim or hit")
            counts[aim][hit] += 1
    if not counts:
        raise ValueError("practice CSV has no throws")
    return Model({"base":"club", "name":name, "overrides":dict(counts)})
