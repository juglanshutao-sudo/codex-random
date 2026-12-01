"""Slow cell-level check, intended only for small arenas."""
from itertools import groupby


def free_runs(cells):
    offset = 0
    for is_free, group in groupby(cells, key=lambda owner: owner is None):
        length = sum(1 for _ in group)
        if is_free:
            yield offset, length
        offset += length


def oracle(requests, capacity, policy):
    """Requests are (id, arrival, departure, size). Yield event tuples."""
    cells = [None] * capacity
    agenda = []
    for ordinal, (ident, arrival, departure, size) in enumerate(requests):
        agenda.extend([(arrival, 1, ordinal, ident, size),
                       (departure, 0, ordinal, ident, size)])
    for tick, arriving, _, ident, size in sorted(agenda):
        holes = list(free_runs(cells))
        largest = max((length for start, length in holes), default=0)
        available = cells.count(None)
        address = None
        if arriving:
            candidates = [(start, length) for start, length in holes if length >= size]
            if candidates:
                if policy == "best":
                    candidates.sort(key=lambda hole: (hole[1], hole[0]))
                address = candidates[0][0]
                cells[address:address + size] = [ident] * size
                status = "placed"
            else:
                status = "capacity" if available < size else "fragmentation"
        elif ident in cells:
            address = cells.index(ident)
            if cells.count(ident) != size:
                raise AssertionError(f"lost cells for {ident}")
            cells[address:address + size] = [None] * size
            status = "released"
        else:
            status = "ignored"
        yield tick, "alloc" if arriving else "free", ident, size, status, address, available, largest
    if any(owner is not None for owner in cells):
        raise AssertionError("arena did not drain")
