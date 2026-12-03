"""V0：独立的纸带寻址、可逆性和纸面比例试验。"""
from itertools import product
from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]
corpus = json.loads((root / "corpus.json").read_text())
grid = [leaf["lines"] for leaf in corpus["leaves"]]
poems = set()
for i, digits in enumerate(product(range(4), repeat=6)):
    place = sum(d * 4**(5-slot) for slot, d in enumerate(digits))
    assert i == place
    result = tuple(grid[d][slot] for slot, d in enumerate(digits))
    poems.add(result)
assert len(poems) == 4096
print("V0 combinations", len(poems), "distinct bodies; index 0..4095")
for code in ("141414", "414141", "232323", "323232", "123412", "432143"):
    print(code, "/".join(grid[int(d)-1][i] for i, d in enumerate(code)))
height, width, spine = 297, 210, 24
ys = [height * i / 6 for i in range(1, 6)]
assert ys == [49.5, 99, 148.5, 198, 247.5] and width-spine == 186
print("A4 mm", width, height, "uncut spine", spine, "slits at", ys, "depth", width-spine)
