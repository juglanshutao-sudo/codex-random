"""Reduced ordered Boolean decision diagrams with manager-local integer handles."""
from functools import lru_cache


class LimitError(ValueError):
    """The requested representation exceeds the configured complexity budget."""


class Manager:
    def __init__(self, order, node_limit=100_000):
        self.order = tuple(order)
        self.levels = {name: level for level, name in enumerate(self.order)}
        if len(self.levels) != len(self.order):
            raise ValueError("duplicate variable in order")
        if len(self.order) > 128:
            raise LimitError("at most 128 variables per order")
        if not 1 <= node_limit <= 1_000_000:
            raise ValueError("node limit must be between 1 and 1000000")
        self.node_limit = node_limit
        terminal = (len(self.order), 0, 0)
        self.nodes = [terminal, terminal]
        self.unique = {}

    def node(self, level, low, high):
        if low == high:
            return low
        key = level, low, high
        handle = self.unique.get(key)
        if handle is None:
            if len(self.unique) >= self.node_limit:
                raise LimitError(f"allocated decision nodes exceeded {self.node_limit}; try another order")
            handle = len(self.nodes)
            self.nodes.append(key)
            self.unique[key] = handle
        return handle

    def apply(self, symbol, left, right):
        terminal_values = {"&": (0, 0, 0, 1), "|": (0, 1, 1, 1),
                           "^": (0, 1, 1, 0), "->": (1, 1, 0, 1), "<->": (1, 0, 0, 1)}
        truth = terminal_values[symbol]
        cache = {}

        def recurse(a, b):
            if a < 2 and b < 2:
                return truth[2 * a + b]
            if a == b:
                if truth[0] == truth[3]:
                    return truth[0]
                if (truth[0], truth[3]) == (0, 1):
                    return a
            key = a, b
            if key in cache:
                return cache[key]
            a_level, a_low, a_high = self.nodes[a]
            b_level, b_low, b_high = self.nodes[b]
            top = min(a_level, b_level)
            if a_level > top:
                a_low = a_high = a
            if b_level > top:
                b_low = b_high = b
            low = recurse(a_low, b_low)
            high = recurse(a_high, b_high)
            handle = self.node(top, low, high)
            if len(cache) >= max(1024, 4 * self.node_limit):
                raise LimitError("apply exceeded its node-pair budget; try another order")
            cache[key] = handle
            return handle

        return recurse(left, right)

    def evaluate(self, root, values):
        while root > 1:
            level, low, high = self.nodes[root]
            root = high if values[self.order[level]] else low
        return root

    def count(self, root):
        @lru_cache(None)
        def suffix(handle):
            if handle < 2:
                return handle
            level, low, high = self.nodes[handle]
            return sum(suffix(child) << (self.nodes[child][0] - level - 1)
                       for child in (low, high))

        return suffix(root) << self.nodes[root][0]

    def witness(self, root):
        if root == 0:
            return None
        values = dict.fromkeys(self.order, 0)
        while root > 1:
            level, low, high = self.nodes[root]
            if low:
                root = low
            else:
                values[self.order[level]] = 1
                root = high
        return values

    def reachable(self, roots):
        pending = list(roots)
        visited = set()
        while pending:
            handle = pending.pop()
            if handle < 2 or handle in visited:
                continue
            visited.add(handle)
            pending.extend(self.nodes[handle][1:])
        return visited
