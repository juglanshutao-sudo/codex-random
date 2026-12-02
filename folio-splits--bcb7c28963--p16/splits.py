"""Bit masks use a single shared, lexicographically sorted leaf index."""


def canonical(side, universe):
    """Prefer the smaller side; on a tie prefer the side with the first leaf."""
    other = universe ^ side
    if side.bit_count() == other.bit_count():
        return side if side & 1 else other
    return side if side.bit_count() < other.bit_count() else other


def crossing(left, right, universe):
    """Give one leaf index per intersection or None when splits can coexist."""
    cells = (left & right, left & ~right, right & ~left, universe & ~(left | right))
    if all(cells):
        return tuple((cell & -cell).bit_length() - 1 for cell in cells)
    return None
