"""Bounded-delay batch best fit and a separate exact small-instance oracle."""
from dataclasses import asdict, dataclass
from itertools import islice


def positive(value, label):
    if type(value) is not int or value < 1:
        raise ValueError(f"{label} must be a positive integer")
    return value


@dataclass(frozen=True)
class Placement:
    arrival: int
    size: int
    released: int
    bin: int


def placements(sizes, capacity, batch):
    """Consume at most one batch at a time. All indices start at zero."""
    positive(capacity, "capacity")
    positive(batch, "batch")
    items = enumerate(sizes)
    space = []
    while group := list(islice(items, batch)):
        for _, size in group:
            if positive(size, "item size") > capacity:
                raise ValueError(f"item {size} exceeds capacity {capacity}")
        released = group[-1][0]
        for arrival, size in sorted(group, key=lambda item: -item[1]):
            fit = min(((r, i) for i, r in enumerate(space) if r >= size), default=None)
            if fit is None:
                bin_id = len(space)
                space.append(capacity)
            else:
                bin_id = fit[1]
            space[bin_id] -= size
            yield Placement(arrival, size, released, bin_id)


def lower_bound(sizes, capacity):
    volume = (sum(sizes) + capacity - 1) // capacity
    return max(volume, sum(2 * size > capacity for size in sizes))


def optimum(sizes, capacity):
    """Subset DP minimizing (bins opened, load in last bin) over permutations."""
    positive(capacity, "capacity")
    if len(sizes) > 16:
        raise ValueError("exact oracle accepts at most 16 items")
    if any(positive(x, "item size") > capacity for x in sizes):
        raise ValueError("item exceeds capacity")
    states = [(0, 0)]
    for mask in range(1, 1 << len(sizes)):
        best = (len(sizes) + 1, 0)
        remaining = mask
        while remaining:
            bit = remaining & -remaining
            size = sizes[bit.bit_length() - 1]
            count, filled = states[mask ^ bit]
            candidate = ((count + 1, size) if count == 0 or filled + size > capacity
                         else (count, filled + size))
            best = min(best, candidate)
            remaining ^= bit
        states.append(best)
    return states[-1][0]


def certificate(sizes, capacity, batch):
    trace = list(placements(sizes, capacity, batch))
    return dict(capacity=capacity, batch=batch, items=sizes,
                bins=max((x.bin + 1 for x in trace), default=0),
                volume_and_large_item_bound=lower_bound(sizes, capacity),
                placements=[asdict(p) for p in trace])


def verify(doc):
    """Replay the published policy against its inventory in arrival order."""
    if not isinstance(doc, dict) or not isinstance(doc.get("items"), list):
        raise ValueError("certificate needs an item list")
    for key in ("capacity", "batch", "placements", "bins", "volume_and_large_item_bound"):
        if key not in doc:
            raise ValueError(f"missing field {key}")
    items = doc["items"]
    cap = positive(doc["capacity"], "capacity")
    batch = positive(doc["batch"], "batch")
    for x in items:
        if positive(x, "item") > cap:
            raise ValueError("oversized item")
    if not isinstance(doc["placements"], list) or len(doc["placements"]) != len(items):
        raise ValueError("wrong number of placements")
    loads = []
    for start in range(0, len(items), batch):
        end = min(start + batch, len(items))
        arrival_ids = sorted(range(start, end), key=lambda a: (-items[a], a))
        for row, a in zip(doc["placements"][start:end], arrival_ids):
            if not isinstance(row, dict) or any(type(row.get(k)) is not int for k in ("arrival", "released", "size", "bin")):
                raise ValueError("malformed placement")
            size = items[a]
            if (row["arrival"], row["size"], row["released"]) != (a, size, end - 1):
                raise ValueError(f"item, release time or order invalid at arrival {a}")
            eligible = [i for i, load in enumerate(loads) if load + size <= cap]
            dest = max(eligible, key=loads.__getitem__) if eligible else len(loads)
            if dest != row["bin"]:
                raise ValueError(f"invalid best fit bin at arrival {a}")
            if not eligible:
                loads.append(0)
            loads[dest] += size
    if type(doc["bins"]) is not int or doc["bins"] != len(loads):
        raise ValueError("incorrect total bin count")
    if type(doc["volume_and_large_item_bound"]) is not int or doc["volume_and_large_item_bound"] != lower_bound(items, cap):
        raise ValueError("incorrect lower bound")
    if "exact_optimum" in doc:
        claimed = doc["exact_optimum"]
        if type(claimed) is not int or claimed != optimum(items, cap):
            raise ValueError("incorrect exact optimum")
    return len(loads)
