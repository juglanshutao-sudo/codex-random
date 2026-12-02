"""Topology checks independent of rendering; run directly from this directory."""
from itertools import product
from knot import BORDERS, FIELDS, Diagram, neighbor, seeded_tiles, solve, validate_tiles


def audit(diagram):
    seen = set()
    visits = []
    for loop, word in zip(diagram.loops, diagram.words):
        for s, following in zip(loop, loop[1:] + loop[:1]):
            assert (following.row, following.col, following.enter) == neighbor(
                s.row, s.col, s.leave, diagram.rows, diagram.cols, diagram.border)
            for port in (s.enter, s.leave):
                address = (s.row, s.col, port)
                assert address not in seen
                seen.add(address)
        assert [s.crossing for s in loop if s.crossing] == list(map(abs, word))
        assert all((a > 0) != (b > 0) for a, b in zip(word, word[1:] + word[:1]))
        visits.extend(word)
    expected = list(range(1, len(diagram.crossings) + 1))
    assert sorted(v for v in visits if v > 0) == expected
    assert sorted(-v for v in visits if v < 0) == expected
    assert len(seen) == diagram.cols * diagram.rows * 4


def rejected(fn, value):
    try:
        fn(value)
    except ValueError:
        return
    raise AssertionError(value)


if __name__ == "__main__":
    count = 0
    for row in product("XLR", repeat=6):
        for border in BORDERS:
            audit(Diagram(["".join(row)], border))
            count += 1
    for seed in range(24):
        for field in FIELDS:
            for border in BORDERS:
                audit(Diagram(seeded_tiles(str(seed), 6, 32, field), border))
                count += 1
    for bad in ([[] , [1]], [[1, 2]], [[1, 2, 1, 2]]):
        rejected(solve, bad)
    for grid in ([], ["XXXXXX", "X"], ["XXXXX"], ["111111"]):
        rejected(validate_tiles, grid)
    print(f"{count} diagrams verified: complete port coverage, cyclic closure, opposite crossing passes and alternating words.")
    print("Three invalid crossing words and four malformed tile fields rejected.")
