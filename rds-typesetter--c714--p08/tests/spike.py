"""Compare group ordering strategies on the three-group reference excerpt."""
from itertools import permutations
from pathlib import Path

source = Path(__file__).resolve().parents[1] / "examples" / "jack.hex"
groups = []
for line in source.read_text().splitlines():
    if line and not line.startswith("#"):
        _, b, c, d = line.split()
        groups.append((int(b, 16) & 15, bytes.fromhex(c + d)))

def read(groups):
    return b"".join(payload for _, payload in groups).split(b"\r", 1)[0]

for order in permutations(groups):
    expected = b"JACK 96.9"
    direct = read(order) == expected
    by_address = read(sorted(order)) == expected
    print("order", "".join(str(addr) for addr, _ in order),
          "arrival", direct, "addressed", by_address)
    assert by_address
assert sum(read(order) == expected for order in permutations(groups)) == 1
gap = {addr for addr, _ in groups[::2]}
print("missing", sorted(set(range(3)) - gap))
assert set(range(3)) - gap == {1}
