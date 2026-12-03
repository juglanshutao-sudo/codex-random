from collections import Counter
from dataclasses import dataclass, field
from math import ceil


@dataclass
class Sample:
    reads: Counter = field(default_factory=Counter)
    writes: int = 0
    writes_by_reads: Counter = field(default_factory=Counter)

    def add(self, trace):
        self.reads[trace.reads] += 1
        self.writes += trace.writes
        self.writes_by_reads[trace.reads] += trace.writes

    def extend(self, sample):
        self.reads.update(sample.reads)
        self.writes += sample.writes
        self.writes_by_reads.update(sample.writes_by_reads)

    def percentile(self, fraction):
        rank = ceil(fraction * self.reads.total())
        seen = 0
        for value, count in sorted(self.reads.items()):
            seen += count
            if seen >= rank:
                return value

    def summary(self):
        n = self.reads.total()
        return (n, sum(v * k for v, k in self.reads.items()) / n, self.percentile(.5),
                self.percentile(.95), max(self.reads), self.writes / n)
