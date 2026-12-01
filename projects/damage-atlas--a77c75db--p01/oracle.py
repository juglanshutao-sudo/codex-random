"""Separate small-instance checker using set partitions and direct min/max."""

def partitions(n):
    groups = []

    def visit(index):
        if index == n:
            yield tuple(tuple(g) for g in groups)
            return
        for group in groups:
            group.append(index)
            yield from visit(index + 1)
            group.pop()
        groups.append([index])
        yield from visit(index + 1)
        groups.pop()

    yield from visit(0)


def fill(rects, groups):
    total = 0
    for members in groups:
        rs = [rects[i] for i in members]
        w = max(r[2] for r in rs) - min(r[0] for r in rs)
        h = max(r[3] for r in rs) - min(r[1] for r in rs)
        total += w * h
    return total


if __name__ == "__main__":
    points = [(7, 7), (7, 1), (2, 0), (0, 7)]
    rects = [(x, y, x + 1, y + 1) for x, y in points]
    results = sorted((fill(rects, groups) + 24 * len(groups), groups)
                     for groups in partitions(len(rects)))
    print("Four unit rectangles; per-region penalty = 24")
    for cost, groups in results:
        print(f"{cost:3d}", "/".join("".join("ABCD"[i] for i in g) for g in groups))
