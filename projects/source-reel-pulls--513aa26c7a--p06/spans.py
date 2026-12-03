"""Half-open source ranges and minimal transfer spans, in integer frames."""


def union(spans):
    """Return disjoint runs. Touching exclusive ends have no gap to transfer."""
    runs = []
    for start, end in sorted(spans):
        if start >= end:
            raise ValueError("a source interval must have positive length")
        if runs and start <= runs[-1][1]:
            runs[-1] = (runs[-1][0], max(runs[-1][1], end))
        else:
            runs.append((start, end))
    return runs
