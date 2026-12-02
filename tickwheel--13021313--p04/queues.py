"""Integer-time FIFO future-event lists. Keys are (timestamp, insertion ID)."""
from dataclasses import dataclass


@dataclass
class Work:
    probes: int = 0
    comparisons: int = 0
    fallback_pops: int = 0
    migrations: int = 0
    rebuilds: int = 0


class Node:
    __slots__ = ("key", "next")

    def __init__(self, key):
        self.key = key
        self.next = None


class Calendar:
    """One sorted linked list per physical bucket. Cursor is an absolute bin."""
    def __init__(self, bins, width, adaptive=False, work=None):
        if bins < 1 or width < 1:
            raise ValueError("positive bin count and width required")
        self.bins, self.width = bins, width
        self.heads = [None] * bins
        self.tails = [None] * bins
        self.now = self.cursor = self.size = 0
        self.adaptive, self.work = adaptive, work
        self.period_start = self.seen = 0

    def less(self, left, right):
        if self.work is not None:
            self.work.comparisons += 1
        return left < right

    def push(self, key):
        if key[0] < self.now:
            raise ValueError("cannot schedule before the current time")
        self._insert(Node(key))
        self.size += 1

    def _insert(self, node):
        slot = (node.key[0] // self.width) % self.bins
        head, tail = self.heads[slot], self.tails[slot]
        if head is None:
            self.heads[slot] = self.tails[slot] = node
        elif not self.less(node.key, tail.key):
            tail.next = node
            self.tails[slot] = node
        elif self.less(node.key, head.key):
            node.next = head
            self.heads[slot] = node
        else:
            previous = head
            while self.less(previous.next.key, node.key):
                previous = previous.next
            node.next = previous.next
            previous.next = node

    def pop(self):
        if not self.size:
            raise IndexError("empty queue")
        for absolute in range(self.cursor, self.cursor + self.bins):
            slot = absolute % self.bins
            head = self.heads[slot]
            if self.work is not None:
                self.work.probes += 1
            if head is not None and head.key[0] // self.width == absolute:
                break
        else:
            # All eligible heads are beyond this revolution. Jump to the earliest.
            best = None
            for i, candidate in enumerate(self.heads):
                if self.work is not None:
                    self.work.probes += 1
                if candidate is not None and (best is None or self.less(candidate.key, best.key)):
                    slot, best = i, candidate
            head = best
            if self.work is not None:
                self.work.fallback_pops += 1
        self.heads[slot] = head.next
        if head.next is None:
            self.tails[slot] = None
        self.size -= 1
        self.now = head.key[0]
        self.cursor = self.now // self.width
        if self.adaptive:
            self.seen += 1
            if self.seen == 128:
                proposed = max(1, 2 * (self.now - self.period_start) // self.seen)
                self.period_start, self.seen = self.now, 0
                if proposed >= 2 * self.width or self.width >= 2 * proposed:
                    self._rebin(proposed)
        return head.key

    def _rebin(self, width):
        old = self.heads
        self.width, self.cursor = width, self.now // width
        self.heads = [None] * self.bins
        self.tails = [None] * self.bins
        if self.work is not None:
            self.work.rebuilds += 1
            self.work.migrations += self.size
        for node in old:
            while node is not None:
                following = node.next
                node.next = None
                self._insert(node)
                node = following


class BinaryHeap:
    """Array-backed binary min-heap; pair comparisons use the same counter."""
    def __init__(self, work=None):
        self.data, self.work = [], work

    def less(self, left, right):
        if self.work is not None:
            self.work.comparisons += 1
        return left < right

    def push(self, key):
        data = self.data
        index = len(data)
        data.append(key)
        while index:
            parent = (index - 1) // 2
            if not self.less(key, data[parent]):
                break
            data[index] = data[parent]
            index = parent
        data[index] = key

    def pop(self):
        data = self.data
        if not data:
            raise IndexError("empty queue")
        root, last = data[0], data.pop()
        if data:
            i = 0
            while 2 * i + 1 < len(data):
                child = 2 * i + 1
                if child + 1 < len(data) and self.less(data[child + 1], data[child]):
                    child += 1
                if not self.less(data[child], last):
                    break
                data[i] = data[child]
                i = child
            data[i] = last
        return root
