"""V0. Hand-labeled six-pixel row, exhaustive small-width checks."""
from allocation import place_runs

if __name__ == "__main__":
    # A | B | C | DE | F. B and DE may stretch independently.
    for width in range(3, 16):
        plan = place_runs(6, [(1, 2), (3, 5)], width)
        widths = [e - d for _, _, _, d, e in plan]
        assert sum(widths) == width and widths[::2] == [1, 1, 1]
        if width == 6:
            assert widths == [1, 1, 1, 2, 1]
        if width == 11:
            assert widths == [1, 3, 1, 5, 1]
        print(f"{width:2} -> {widths}")
    try:
        place_runs(6, [(1, 2), (3, 5)], 2)
    except ValueError as exc:
        print("width 2 rejected:", exc)
    else:
        raise AssertionError("width 2 unexpectedly accepted")
