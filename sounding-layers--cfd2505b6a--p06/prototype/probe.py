"""V0 tests the first Fairbanks inversion and a missing-temperature break."""
from pathlib import Path

rows = (Path(__file__).resolve().parents[1] / "data/fairbanks-20000101.txt").read_text().splitlines()
numlev = int(rows[0][32:36])
assert rows[numlev + 1].startswith("#")
pairs = [(int(row[16:21]), int(row[22:27])) for row in rows[1:9]]
assert all(b[0] > a[0] for a, b in zip(pairs, pairs[1:]))
assert all(b[1] > a[1] for a, b in zip(pairs[:6], pairs[1:7]))
assert pairs[7][1] < pairs[6][1]
print("source", rows[0])
print("excerpt lines 2..8 (GPH m, TEMP tenths C):", pairs[:7])
print("rise C =", (pairs[6][1] - pairs[0][1]) / 10, "depth m =", pairs[6][0] - pairs[0][0])
for sentinel in (-8888, -9999):
    mutated = [pairs[0], (pairs[1][0], sentinel), pairs[2]]
    naive = [x for x in mutated if x[1] not in (-8888, -9999)]
    adjacent = [(a,b) for a,b in zip(mutated, mutated[1:]) if min(a[1],b[1]) > -8888]
    print("injected", sentinel, "drop-missing-first rise C =", (naive[1][1]-naive[0][1])/10, "supported edges =", len(adjacent))
    assert not adjacent
print("Limits: one observed warming run; profile-wide segmentation, nonpressure block and quality flags pending.")
