"""Compare person-pair keys with family-qualified keys when the same pair has two family records."""
from collections import defaultdict
from pathlib import Path
import sys

sample = (Path(sys.argv[1]) if len(sys.argv) > 1 else
          Path(__file__).resolve().parents[1] / "examples/harbor.ged")
pairs = defaultdict(list)
families = {}
family = None
for lineno, raw in enumerate(sample.read_text(encoding="utf-8-sig").splitlines(), 1):
    fields = raw.split()
    if fields[0] == "0":
        family = fields[1] if fields[-1] == "FAM" else None
        if family:
            families[family] = []
    elif family and fields[1] in ("HUSB", "WIFE"):
        families[family].append((fields[2], lineno))
for family, members in families.items():
    pair = tuple(sorted(person for person, line in members))
    pairs[pair].append((family, [line for person, line in members]))
print("Unqualified person pairs:", len(pairs))
print("Family-qualified links:", len(families))
for pair, claims in pairs.items():
    print(*pair, claims)
assert max(map(len, pairs.values())) == 2
