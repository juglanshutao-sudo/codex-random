"""Pagination over written measures, with separate states for recto and verso."""
from fractions import Fraction as F


def boundaries(bars, clock, required):
    edges = []
    for i, (a, b) in enumerate(zip(bars, bars[1:]), 1):
        cut = a.end
        last = max((n.end for n in a.notes), default=a.start)
        first = min((n.start for n in b.notes), default=b.end)
        before = clock.seconds(cut) - clock.seconds(last)
        after = clock.seconds(first) - clock.seconds(cut)
        # Each bar can contribute time to both neighboring turns. Reserve opposite
        # halves, measured in seconds, so two recommended actions cannot overlap.
        left = min(before, (clock.seconds(cut) - clock.seconds(a.start)) / 2)
        right = min(after, (clock.seconds(b.end) - clock.seconds(cut)) / 2)
        ending = [n for n in a.notes if n.end == last]
        starting = [n for n in b.notes if n.start == first]
        held = sorted({n.label for n in ending if n.end == cut and 'start' in n.ties}
                      & {n.label for n in starting if n.start == cut and 'stop' in n.ties})
        caveats = sorted(set(a.caveats + b.caveats))
        window = left + right
        if caveats:
            status = 'review'
        elif window < required:
            status = 'short'
        else:
            status = 'fits'
        if held:
            reason = '跨小节延音：' + '、'.join(held)
        elif not before and not after:
            reason = '线前需奏至小节末，线后立即接音'
        elif window < required:
            reason = '可分配空窗不足，还差 %.3f 秒' % float(required - window)
        else:
            reason = '可在所列区间完成翻页'
        if caveats:
            reason += '。' + '；'.join(caveats)
        edges.append(dict(after_index=i, before_label=a.label, next_label=b.label,
                          at=clock.seconds(cut), before=before, after=after,
                          start=clock.seconds(cut) - left, end=clock.seconds(cut) + right,
                          seconds=window, status=status, reason=reason,
                          release=sorted({n.label for n in ending}),
                          attack=sorted({n.label for n in starting})))
    return edges


def physical(page_number, layout):
    return layout == 'single' or page_number % 2 == 1


def metrics(sizes, edges, required, cap, layout):
    at = 0
    trouble = 0
    missing = F(0)
    for p, size in enumerate(sizes[:-1], 1):
        at += size
        if physical(p, layout):
            e = edges[at - 1]
            trouble += int(e['status'] != 'fits')
            missing += max(F(0), required - e['seconds'])
    return trouble, missing, len(sizes), sum((cap-s)**2 for s in sizes)


def paginate(n, edges, required, cap, layout):
    # An edge cost is additive. At a given end measure and parity, a cheaper
    # prefix dominates every more expensive prefix for every continuation.
    costs = {(0, 0): (0, F(0), 0, 0)}
    back = {}
    gaps = [(e['status'] != 'fits', max(F(0), required - e['seconds'])) for e in edges]
    for start in range(n):
        for parity in (0, 1):
            if (start, parity) not in costs:
                continue
            bad, short, count, space = costs[start, parity]
            for end in range(start+1, min(n, start+cap)+1):
                turn = end < n and physical(count + 1, layout)
                extra, loss = gaps[end-1] if turn else (0, 0)
                cost = (bad + extra, short + loss, count+1, space+(cap-(end-start))**2)
                key = (end, 1-parity)
                if key not in costs or cost < costs[key]:
                    costs[key] = cost
                    back[key] = (start, parity)
    curr = min((k for k in costs if k[0] == n), key=costs.get)
    sizes = []
    while curr[0]:
        prev = back[curr]
        sizes.append(curr[0] - prev[0])
        curr = prev
    return list(reversed(sizes))
