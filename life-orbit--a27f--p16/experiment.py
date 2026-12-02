"""Test orbit certificates against exhaustive small seeds and a dense bitmap oracle."""
from collections import Counter
from random import Random

from dense_oracle import Frame, observe
from orbit import DEFAULTS, report


def as_rle(cells):
    if not cells:
        return b"x=0,y=0\n!"
    w = max(x for x, _ in cells) + 1
    h = max(y for _, y in cells) + 1
    rows = ["".join("o" if (x, y) in cells else "b" for x in range(w)) for y in range(h)]
    return (f"x={w},y={h}\n" + "$".join(rows) + "!").encode()


def check(cells, horizon):
    raw = as_rle(cells)
    result = report(raw, DEFAULTS | {"generations": horizon})["result"]
    fields = ("classification", "generation", "first_generation", "period", "displacement",
              "first_cells", "end_cells")
    actual = tuple(result.get(key) for key in fields)
    expected = observe(cells, horizon)
    if actual != expected:
        raise AssertionError((raw, actual, expected))
    return result


def main():
    totals = Counter()
    for mask in range(512):
        cells = {(i % 3, i // 3) for i in range(9) if mask & (1 << i)}
        totals[check(cells, 14)["classification"]] += 1
    print("Exhaustive 3x3: 512 seeds, horizon 14, every reported endpoint agrees.", dict(sorted(totals.items())))
    rng = Random(7119)
    totals.clear()
    for _ in range(128):
        cells = {(x, y) for y in range(6) for x in range(7) if rng.random() < 0.37}
        totals[check(cells, 24)["classification"]] += 1
    print("Random 7x6: 128 seeds, seed 7119, horizon 24.", dict(sorted(totals.items())))
    glider = {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)}
    for flip in (False, True):
        for sx in (-1, 1):
            for sy in (-1, 1):
                points = {(y, x) if flip else (x, y) for x, y in glider}
                cells = {(10 + sx*x, 6 + sy*y) for x, y in points}
                result = check(cells, 4)
                assert (result["period"], result["displacement"]) == (4, [sx, sy])
    print("Translated dihedral orbit: 8/8 glider orientations preserve period and transform signed drift.")
    frame = Frame.from_cells(glider)
    for t in range(5):
        print(f"  glider t={t}: live={len(frame.cells())} box={len(frame.rows[0])}x{len(frame.rows)} "
              f"origin=({frame.left},{frame.top}) bitmap=" +
              "/".join("".join("o" if b else "." for b in row) for row in frame.rows))
        frame = frame.advance()


if __name__ == "__main__":
    main()
