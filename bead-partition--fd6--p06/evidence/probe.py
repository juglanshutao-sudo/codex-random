"""V0 independent hand-fixture check, strip file syntax to plain sets."""
from pathlib import Path

fixture = Path(__file__).resolve().parents[1] / "examples"
groups = {}
for line in (fixture / "beads.ndx").read_text().splitlines():
    if line.startswith("["):
        name = line.strip("[] ")
        groups[name] = []
    elif line and not line.startswith(";"):
        groups[name].extend(map(int, line.split()))
gro = (fixture / "beads.gro").read_text().splitlines()
n = int(gro[1])
assert len(gro[2:-1]) == n == 8
a, b = map(set, (groups["A"], groups["B"]))
checks = {"union": (a | b, {1, 2, 4, 5, 8}), "intersection": (a & b, {2}),
          "gap": (set(range(1, n + 1)) - a - b, {3, 6, 7}),
          "A complement": (set(range(1, n + 1)) - a, {3, 4, 6, 7, 8})}
for key, (found, expected) in checks.items():
    assert found == expected
    print(key, *sorted(found))
assert groups["A"] == [5, 1, 2, 2]
print("A source order", *groups["A"])
