"""Maximal floats on both cloth faces, including across repeat joins."""
from itertools import groupby


def runs(line, repeat):
    spans = []
    at = 1
    for value, group in groupby(line):
        length = sum(1 for _ in group)
        spans.append((value, at, at + length - 1, length, "within"))
        at += length
    if repeat and len(spans) == 1:
        value, start, end, _, _ = spans[0]
        yield value, start, end, None, "unbounded"
        return
    if repeat and spans[0][0] == spans[-1][0]:
        first, last = spans[0], spans[-1]
        yield last[0], last[1], first[2], last[3] + first[3], "seam"
        spans = spans[1:-1]
    for value, start, end, length, location in spans:
        if not repeat and (start == 1 or end == at - 1):
            location = "edge"
        yield value, start, end, length, location


def audit(grid, mode, limit, writer):
    stats = {f"{yarn}-{face}": {"maximum": 0, "witness": None, "over_limit": 0}
             for yarn in ("warp", "weft") for face in ("front", "back")}
    directions = (("weft", grid), ("warp", zip(*grid)))
    for yarn, lines in directions:
        axis = "repeat-picks" if yarn == "warp" else "repeat-ends"
        repeat = mode in ("repeat", axis)
        for thread, line in enumerate(lines, 1):
            for warp_up, start, end, length, location in runs(line, repeat):
                face = "front" if bool(warp_up) == (yarn == "warp") else "back"
                bucket = stats[f"{yarn}-{face}"]
                maximum = bucket["maximum"]
                if maximum != "unbounded" and (length is None or length > maximum):
                    bucket["maximum"] = "unbounded" if length is None else length
                    bucket["witness"] = {"thread": thread, "from": start, "to": end,
                                         "location": location}
                if length is None or length > limit:
                    bucket["over_limit"] += 1
                    writer.writerow([face, yarn, thread, start, end,
                                     "unbounded" if length is None else length, location])
    return stats
