"""Single-partition, event-time resequencing. Frontier is exclusive."""
from bisect import bisect_left, insort
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
import heapq


@dataclass(frozen=True)
class Event:
    time: int
    arrival: int
    value: object = None


class LagWindow:
    """Exact sliding nearest-rank quantile with FIFO eviction and sorted lookup."""
    def __init__(self, size, q):
        self.fifo = deque(maxlen=size)
        self.ordered = []
        self.q = q

    def observe(self, lag):
        if len(self.fifo) == self.fifo.maxlen:
            oldest = self.fifo[0]
            del self.ordered[bisect_left(self.ordered, oldest)]
        self.fifo.append(lag)
        insort(self.ordered, lag)
        index = (len(self.ordered) * self.q.numerator - 1) // self.q.denominator
        return self.ordered[index]


class Weir:
    def __init__(self, fixed=None, window=64, q=Fraction(95, 100)):
        if fixed is not None and (type(fixed) is not int or fixed < 0):
            raise ValueError("fixed lag must be a nonnegative integer")
        if type(window) is not int or window < 1 or not 0 < q <= 1:
            raise ValueError("window must be positive and 0 < q <= 1")
        self.fixed = fixed
        self.delays = None if fixed is not None else LagWindow(window, Fraction(q))
        self.heap = []
        self.count = 0
        self.maximum = self.frontier = self.arrival = None
        self.closed = False

    def push(self, event):
        if self.closed:
            raise ValueError("stream closed")
        if type(event.time) is not int or type(event.arrival) is not int:
            raise ValueError("time and arrival must be integers")
        if self.arrival is not None and event.arrival < self.arrival:
            raise ValueError("arrival must be nondecreasing")
        self.count += 1
        self.arrival = event.arrival
        before = self.frontier
        late = before is not None and event.time < before
        if not late:
            heapq.heappush(self.heap, (event.time, self.count, event))
        resident = len(self.heap)
        self.maximum = event.time if self.maximum is None else max(self.maximum, event.time)
        disorder = self.maximum - event.time
        lag = self.fixed
        if lag is None:
            lag = self.delays.observe(disorder)
        proposed = self.maximum - lag
        self.frontier = proposed if before is None else max(before, proposed)
        emitted = []
        while self.heap and self.heap[0][0] < self.frontier:
            emitted.append(heapq.heappop(self.heap))
        trace = dict(seq=self.count, time=event.time, arrival=event.arrival,
                     prior=before, frontier=self.frontier, disorder=disorder, lag=lag,
                     late=late, resident=resident, depth=len(self.heap), released=len(emitted))
        return trace, emitted

    def finish(self):
        self.closed = True
        while self.heap:
            yield heapq.heappop(self.heap)
