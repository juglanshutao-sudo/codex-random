"""Independent full-table reference, including a second copy of input counts.

Use a flat representation instead of the engine's indexes and delta formula.
"""
from collections import Counter, defaultdict


class Oracle:
    def __init__(self, view):
        self.inputs = {side: Counter({(k, v): n for k, group in index.items()
                                     for v, n in group.items()})
                       for side, index in (("left", view.left), ("right", view.right))}
        self.join, self.groups = self.rebuild()
        if self.join != view.join or self.groups != view.by_left:
            raise ArithmeticError("初始视图与全量重算不同")

    def rebuild(self):
        right_keys = defaultdict(list)
        for (k, value), n in self.inputs["right"].items():
            right_keys[k].append((value, n))
        join, groups = {}, Counter()
        for (k, x), n in self.inputs["left"].items():
            for y, m in right_keys[k]:
                join[k, x, y] = n * m
                groups[x] += n * m
        return Counter(join), groups

    def verify(self, changes, view, output, groups):
        for row in changes:
            key = (row["key"], row["value"])
            self.inputs[row["side"]][key] += row["weight"]
        for side in self.inputs:
            counts = self.inputs[side]
            if any(n < 0 for n in counts.values()):
                raise ArithmeticError("全量核对发现输入重数为负")
            self.inputs[side] = +counts
            base = getattr(view, side)
            got = {(k, v): n for k, bucket in base.items() for v, n in bucket.items()}
            if got != dict(self.inputs[side]):
                raise ArithmeticError("原表与独立回放结果不同")
        new_join, new_groups = self.rebuild()
        for old, fresh, actual, published in ((self.join, new_join, view.join, output),
                                              (self.groups, new_groups, view.by_left, groups)):
            expected = fresh.copy()
            expected.subtract(old)
            net = {k: v for k, v in expected.items() if v}
            if dict(fresh) != dict(actual) or net != dict(published):
                raise ArithmeticError("派生快照或已发布差分与全量重算不同")
        self.join, self.groups = new_join, new_groups
