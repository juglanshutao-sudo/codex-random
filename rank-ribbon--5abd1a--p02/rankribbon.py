"""One-pass summaries for signed 64-bit integer streams. Python 3.10+."""
import argparse
from array import array
from bisect import bisect_left
import json
import random
import sys

DEFAULT_PERCENTS = (1, 5, 10, 25, 50, 75, 90, 95, 99)
MAX_COUNT = (1 << 64) - 1


def target(size, numerator, denominator=100):
    if not size or denominator <= 0 or not 0 <= numerator <= denominator:
        raise ValueError("quantiles require a nonempty summary and a fraction in [0,1]")
    return max(1, (size * numerator + denominator - 1) // denominator)


class Stream:
    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.values = array("q")
        self.count = 0

    def observe(self, value):
        if not isinstance(value, int) or not -(1 << 63) <= value < (1 << 63):
            raise ValueError("each observation must be a signed 64-bit integer")
        if self.count == MAX_COUNT:
            raise ValueError("stream exceeds unsigned 64-bit count")
        self.count += 1


class Medoid(Stream):
    def __init__(self, capacity):
        super().__init__(capacity)
        self.weights = array("Q")

    def add(self, value):
        self.observe(value)
        index = bisect_left(self.values, value)
        if index < len(self.values) and self.values[index] == value:
            self.weights[index] += 1
            return
        self.values.insert(index, value)
        self.weights.insert(index, 1)
        if len(self.values) > self.capacity:
            left = min(range(self.capacity), key=lambda i: self.values[i+1] - self.values[i])
            right = left + 1
            if self.weights[left] >= self.weights[right]:
                keep, discard = left, right
            else:
                keep, discard = right, left
            self.weights[keep] += self.weights[discard]
            del self.weights[discard]
            del self.values[discard]

    def quantile(self, numerator, denominator=100):
        rank = target(self.count, numerator, denominator)
        for value, weight in zip(self.values, self.weights):
            rank -= weight
            if rank <= 0:
                return value
        raise RuntimeError("stored weights do not cover requested rank")


class Reservoir(Stream):
    def __init__(self, capacity, seed=0):
        super().__init__(capacity)
        self.random = random.Random(seed)

    def add(self, value):
        self.observe(value)
        if len(self.values) < self.capacity:
            self.values.append(value)
        else:
            index = self.random.randrange(self.count)
            if index < self.capacity:
                self.values[index] = value

    def quantile(self, numerator, denominator=100):
        rank = target(len(self.values), numerator, denominator)
        return sorted(self.values)[rank - 1]


def main():
    parser = argparse.ArgumentParser(description="Estimate integer-stream quantiles from stdin, one integer per line.")
    parser.add_argument("--method", choices=("medoid", "reservoir"), default="medoid")
    parser.add_argument("--capacity", type=int, default=64)
    parser.add_argument("--seed", type=int, default=0, help="sampling seed for reservoir")
    parser.add_argument("--percent", nargs="+", type=int, default=DEFAULT_PERCENTS)
    args = parser.parse_args()
    try:
        sketch = Medoid(args.capacity) if args.method == "medoid" else Reservoir(args.capacity, args.seed)
        for number, line in enumerate(sys.stdin, 1):
            if line.strip():
                try:
                    sketch.add(int(line))
                except ValueError as exc:
                    raise ValueError(f"line {number}: expected a signed 64-bit integer") from exc
        answers = {p: sketch.quantile(p) for p in args.percent}
    except ValueError as exc:
        parser.exit(2, f"rankribbon: {exc}\n")
    print(json.dumps(dict(method=args.method, count=sketch.count, retained=len(sketch.values), quantiles=answers)))


if __name__ == "__main__":
    main()
