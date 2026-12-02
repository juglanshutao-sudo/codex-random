"""Small reproducible experiment on unordered split equivalence and conflict."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from splits import canonical, crossing

all_leaves = 0b11111  # a, b, c, d, e in bit order
ab, ac, cd = 0b00011, 0b00101, 0b01100
assert canonical(ab, all_leaves) == canonical(all_leaves ^ ab, all_leaves)
assert canonical(0b0011, 0b1111) == canonical(0b1100, 0b1111) == 3
assert crossing(ab, cd, all_leaves) is None
assert crossing(ab, ac, all_leaves) == (0, 1, 2, 3)
assert len(set() ^ {ab, cd}) == 2
print("root reversal OK; disjoint splits compatible; ab|cd vs ac|bd witnessed; star RF=2")
