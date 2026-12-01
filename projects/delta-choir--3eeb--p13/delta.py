"""Incremental equijoin of two bags (key, value), plus a count grouped by left value.

Bags index both inputs by key. Commit touches changed rows and matching index
buckets; unlike a full join it need not revisit unrelated keys.
"""
from collections import Counter


def accumulate(counter, key, weight):
    updated = counter.get(key, 0) + weight
    if updated:
        counter[key] = updated
    else:
        counter.pop(key, None)


class View:
    def __init__(self):
        self.left = {}
        self.right = {}
        self.join = Counter()
        self.by_left = Counter()

    def commit(self, changes):
        """Validate a transaction, then publish one delta. Keys and values are strings."""
        deltas = {"left": {}, "right": {}}
        for change in changes:
            if not isinstance(change, dict) or set(change) != {"side", "key", "value", "weight"}:
                raise ValueError("each change needs side, key, value, weight")
            side, key, value, w = (change[k] for k in ("side", "key", "value", "weight"))
            if not isinstance(side, str) or side not in deltas:
                raise ValueError("side must be left or right")
            if not isinstance(key, str) or not isinstance(value, str) or type(w) is not int:
                raise ValueError("key and value must be strings, weight an integer")
            accumulate(deltas[side].setdefault(key, Counter()), value, w)
        for side, index in (("left", self.left), ("right", self.right)):
            for key, updates in deltas[side].items():
                old = index.get(key, {})
                for value, w in updates.items():
                    if old.get(value, 0) + w < 0:
                        raise ValueError(f"transaction retracts missing {side} row {(key, value)!r}")
        output = Counter()

        def product(key, left, right):
            for x, a in left.items():
                for y, b in right.items():
                    accumulate(output, (key, x, y), a * b)

        for key, left_updates in deltas["left"].items():
            product(key, left_updates, self.right.get(key, {}))
            product(key, left_updates, deltas["right"].get(key, {}))
        for key, right_updates in deltas["right"].items():
            product(key, self.left.get(key, {}), right_updates)

        groups = Counter()
        for row, weight in output.items():
            accumulate(self.join, row, weight)
            accumulate(groups, row[1], weight)
        for value, weight in groups.items():
            accumulate(self.by_left, value, weight)
        for side, index in (("left", self.left), ("right", self.right)):
            for key, updates in deltas[side].items():
                bucket = index.setdefault(key, Counter())
                for value, weight in updates.items():
                    accumulate(bucket, value, weight)
                if not bucket:
                    del index[key]
        return output, groups
