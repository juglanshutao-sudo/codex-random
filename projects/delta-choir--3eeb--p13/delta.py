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

    def commit(self, changes, *, work=None, adaptive=True):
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
            try:
                key.encode("utf-8")
                value.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ValueError("key and value must contain valid Unicode scalar values") from exc
            accumulate(deltas[side].setdefault(key, Counter()), value, w)
        next_sizes = {"left": {}, "right": {}}
        for side, index in (("left", self.left), ("right", self.right)):
            for key, updates in deltas[side].items():
                old = index.get(key, {})
                size = len(old)
                for value, w in updates.items():
                    existing = old.get(value, 0)
                    after = existing + w
                    size += (after > 0) - (existing > 0)
                    if after < 0:
                        raise ValueError(f"transaction retracts missing {side} row {(key, value)!r}")
                next_sizes[side][key] = size
        output = Counter()

        pair_products = 0

        rebuilt_keys = 0

        def product(key, left, right, sign=1):
            nonlocal pair_products
            if not left or not right:
                return
            pair_products += len(left) * len(right)
            for x, a in left.items():
                signed_a = a if sign == 1 else -a
                for y, b in right.items():
                    accumulate(output, (key, x, y), signed_a * b)

        for key in deltas["left"].keys() | deltas["right"].keys():
            left, right = self.left.get(key, Counter()), self.right.get(key, Counter())
            dl = deltas["left"].get(key, Counter())
            dr = deltas["right"].get(key, Counter())
            direct = len(dl)*len(right) + len(left)*len(dr) + len(dl)*len(dr)
            size_l = next_sizes["left"].get(key, len(left))
            size_r = next_sizes["right"].get(key, len(right))
            refresh = len(left)*len(right) + size_l*size_r
            if adaptive and refresh < direct:
                # Final input counts are nonnegative. Counter addition drops exact zeros.
                product(key, left, right, -1)
                product(key, left + dl, right + dr)
                rebuilt_keys += 1
            else:
                product(key, dl, right)
                product(key, left, dr)
                product(key, dl, dr)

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
        if work is not None:
            work.update(pair_products=pair_products, full_pairs=len(self.join), rebuilt_keys=rebuilt_keys)
        return output, groups
