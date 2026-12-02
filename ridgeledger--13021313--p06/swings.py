"""Threshold swings for a single uninterrupted sequence of (point index, Decimal metres)."""


def trace_swings(points, threshold, endpoints="qualified"):
    if not points:
        return []
    turns = []

    def add(start, end, decided_at, reason):
        if start[1] == end[1]:
            return
        turns.append({
            "from_point": start[0], "to_point": end[0], "decision_point": decided_at[0],
            "from_m": start[1], "to_m": end[1], "delta_m": end[1] - start[1],
            "reason": reason,
        })

    first = low = high = pivot = extreme = points[0]
    direction = 0
    for current in points[1:]:
        level = current[1]
        if direction == 0:
            if level < low[1]:
                low = current
            if level > high[1]:
                high = current
            if high[1] == low[1] or high[1] - low[1] < threshold:
                continue
            direction = 1 if level == high[1] else -1
            pivot = low if direction > 0 else high
            extreme = current
            if endpoints == "include":
                add(first, pivot, current, "opening-residual")
            continue

        extension = direction * (level - extreme[1])
        if extension > 0:
            extreme = current
        elif extension < 0 and -extension >= threshold:
            add(pivot, extreme, current, "reversal")
            pivot, extreme, direction = extreme, current, -direction

    last = points[-1]
    if direction:
        add(pivot, extreme, last, "run-close")
        if endpoints == "include":
            add(extreme, last, last, "closing-residual")
    elif endpoints == "include":
        add(first, last, last, "unqualified-net")
    return turns
