"""Row-cycle switches. Public row/beat numbers start at 1."""


def cycles(grid, first, second):
    if any(type(r) is not int or not 1 <= r <= len(grid) for r in (first, second)) or first == second:
        raise ValueError("select two different voice numbers within the score")
    top, bottom = grid[first - 1], grid[second - 1]
    successor = dict(zip(top, bottom))
    unseen = set(top)
    result = []
    for seed in top:
        if seed not in unseen:
            continue
        orbit = []
        symbol = seed
        while symbol in unseen:
            unseen.remove(symbol)
            orbit.append(symbol)
            symbol = successor[symbol]
        result.append(orbit)
    return result


def switch(grid, first, second, seed):
    orbits = cycles(grid, first, second)
    orbit = next((orbit for orbit in orbits if seed in orbit), None)
    if orbit is None:
        raise ValueError("anchor must name a symbol on the score")
    if not 1 < len(orbit) < len(grid):
        raise ValueError("this orbit covers the whole phrase; try another voice pair")
    selected = set(orbit)
    changed = [row[:] for row in grid]
    beats = []
    a, b = changed[first - 1], changed[second - 1]
    for column, symbol in enumerate(grid[first - 1]):
        if symbol in selected:
            a[column], b[column] = b[column], a[column]
            beats.append(column + 1)
    return changed, beats
