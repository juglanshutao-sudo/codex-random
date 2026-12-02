"""Fixed and proportional run placement, in integer pixel edge coordinates."""


def place_runs(length, stretch, target):
    """Split the available pixels by largest remainder, ties left to right."""
    expandable = sum(end - start for start, end in stretch)
    fixed = length - expandable
    if target < fixed:
        raise ValueError(f"target {target} smaller than fixed extent {fixed} px")
    budget = target - fixed
    lengths = [end - start for start, end in stretch]
    quotas = [divmod(size * budget, expandable) for size in lengths]
    widths = [whole for whole, _ in quotas]
    priority = sorted(range(len(quotas)), key=lambda i: -quotas[i][1])
    for index in priority[:budget - sum(widths)]:
        widths[index] += 1

    placements = []
    src = dst = 0
    for (start, end), width in zip(stretch, widths):
        if src < start:
            next_dst = dst + start - src
            placements.append(("fixed", src, start, dst, next_dst))
            dst = next_dst
        placements.append(("stretch", start, end, dst, dst + width))
        src, dst = end, dst + width
    if src < length:
        placements.append(("fixed", src, length, dst, dst + length - src))
    return placements
