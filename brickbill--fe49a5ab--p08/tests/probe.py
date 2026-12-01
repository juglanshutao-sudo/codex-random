"""V0: prove that four repeated foot references at two depths remain distinguishable."""
from pathlib import Path

model = Path(__file__).resolve().parents[1] / "examples" / "dock.mpd"
blocks = {}
for number, line in enumerate(model.read_text().splitlines(), start=1):
    if line.startswith("0 FILE "):
        active = line[7:].casefold()
        blocks[active] = []
    elif line.startswith("1 "):
        words = line.split(maxsplit=14)
        blocks[active].append((number, words[1], words[14].casefold()))


def enumerate_bricks(name, color, lines=()):
    for n, local, child in blocks[name]:
        actual = color if local == "16" else local
        if child in blocks:
            yield from enumerate_bricks(child, actual, lines + (n,))
        else:
            yield child, actual, lines + (n,)


rows = list(enumerate_bricks("dock.ldr", "16"))
for row in rows:
    print(*row)
feet = [(color, lines) for part, color, lines in rows if part == "3004.dat"]
assert sorted(c for c,p in feet) == ["1", "1", "4", "4"] and len({p for c,p in feet}) == 4
print("4 distinct inherited-color foot paths; 2 fixed-color top plates")
