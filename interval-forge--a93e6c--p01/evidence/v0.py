"""Small independent feasibility probe. Run from the project directory."""
import csv
from pathlib import Path


def rows(path):
    with path.open(newline="") as handle:
        for identifier, start, end in list(csv.reader(handle))[1:]:
            yield identifier, int(start), int(end)


left = list(rows(Path("examples/alerts.csv")))
right = list(rows(Path("examples/releases.csv")))
found = []
for aid, a, b in left:
    for bid, c, d in right:
        # Discrete ticks are small enough to use an explicit set intersection.
        ticks = sorted(set(range(a, b)) & set(range(c, d)))
        if ticks:
            found.append((aid, bid, str(ticks[0]), str(ticks[-1] + 1)))
expected = [('a', 'p', '1', '2'), ('b', 'q', '2', '3'), ('c', 'q', '2', '3')]
assert found == expected
import sys
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["left_id", "right_id", "start", "end"])
writer.writerows(found)
