"""Three-level, latest-version-only, in-memory LSM cost model."""
from bisect import bisect_left, bisect_right
from collections import Counter, deque
from dataclasses import dataclass

from bloom import Bloom

WIDTH = 24
POLICIES = ("roundrobin", "overlap", "cold", "heat")


@dataclass(eq=False)
class Run:
    ident: int
    born: int
    lo: int
    hi: int
    data: dict
    bloom: Bloom | None = None

    @property
    def size(self):
        return len(self.data) * WIDTH


class Store:
    def __init__(self, rows=64, policy="heat", log=None, bloom_bits=0):
        if type(bloom_bits) is not int or not 0 <= bloom_bits <= 32:
            raise ValueError("bloom_bits must be an integer from 0 to 32")
        self.bloom_bits = bloom_bits
        self.rows = rows
        self.policy = policy
        self.log = log
        self.step = 0
        self.mem = {}
        self.levels = [[], [], []]
        self.starts = [[], [], []]
        self.serial = 0
        self.picks = [0, 0, 0]
        self.stats = Counter()
        self.credit = 0
        self.cursor = [-1, -1]
        self.window = deque(maxlen=256)

    def emit(self, kind, **fields):
        if self.log is not None:
            self.log(dict(event=self.step, kind=kind, **fields))

    def install(self, level, items):
        created = []
        for i in range(0, len(items), self.rows):
            entries = items[i:i + self.rows]
            self.serial += 1
            run = Run(self.serial, self.picks[level], entries[0][0], entries[-1][0], dict(entries))
            if self.bloom_bits:
                run.bloom = Bloom(run.data, self.bloom_bits)
                self.stats["bloom_bytes_built"] += len(run.bloom.bitmap)
            self.levels[level].append(run)
            created.append(run.ident)
        if level:
            self.levels[level].sort(key=lambda run: run.lo)
            self.starts[level] = [run.lo for run in self.levels[level]]
        return created

    def write(self, key, version, value):
        self.mem[key] = (version, value)
        self.stats["user_bytes"] += WIDTH
        if len(self.mem) == self.rows:
            self.flush("online")

    def flush(self, phase):
        if self.mem:
            ids = self.install(0, sorted(self.mem.items()))
            size = len(self.mem) * WIDTH
            self.stats[phase + "_flush"] += size
            self.emit("flush", phase=phase, output=ids, output_bytes=size)
            self.mem.clear()

    def candidates(self, key):
        for run in self.levels[0]:
            if run.lo <= key <= run.hi:
                yield run
        for level in (1, 2):
            pos = bisect_right(self.starts[level], key) - 1
            if pos >= 0:
                run = self.levels[level][pos]
                if key <= run.hi:
                    yield run

    def lookup(self, key):
        if key in self.mem:
            return self.mem[key], 0
        best = None
        probes = 0
        for run in self.candidates(key):
            if run.bloom is not None:
                self.stats["bloom_checks"] += 1
                if not run.bloom.maybe_contains(key):
                    self.stats["bloom_negatives"] += 1
                    continue
            probes += 1
            record = run.data.get(key)
            if run.bloom is not None:
                outcome = "bloom_false_positives" if record is None else "bloom_true_positives"
                self.stats[outcome] += 1
            if record is not None and (best is None or record[0] > best[0]):
                best = record
        return best, probes

    def overlaps(self, level, source):
        starts = self.starts[level + 1]
        runs = self.levels[level + 1]
        first = max(0, bisect_right(starts, source.lo) - 1)
        stop = bisect_right(starts, source.hi)
        return [run for run in runs[first:stop] if run.hi >= source.lo]

    def merge(self, level, source, phase, parents=None):
        if parents is None:
            parents = self.overlaps(level, source)
        inputs = [source, *parents]
        self.levels[level].remove(source)
        if level:
            self.starts[level] = [run.lo for run in self.levels[level]]
        excluded = set(parents)
        self.levels[level + 1] = [run for run in self.levels[level + 1] if run not in excluded]
        merged = {}
        for run in inputs:
            for key, record in run.data.items():
                old = merged.get(key)
                if old is None or record[0] > old[0]:
                    merged[key] = record
        obsolete = sum(len(run.data) for run in inputs) - len(merged)
        dropped = 0
        if level == 1:
            # Unselected bottom files have disjoint ranges. Upper files may be older.
            upper = self.levels[0] + self.levels[1]
            for key, (_, value) in list(merged.items()):
                if value is None and not any(run.lo <= key <= run.hi for run in upper):
                    del merged[key]
                    dropped += 1
        self.picks[level] += 1
        ids = self.install(level + 1, sorted(merged.items()))
        read = sum(run.size for run in inputs)
        written = len(merged) * WIDTH
        self.stats[phase + "_read"] += read
        self.stats[phase + "_write"] += written
        self.stats["obsolete"] += obsolete
        self.stats["tombstones_gc"] += dropped
        self.emit("merge", phase=phase, level=level, source=source.ident,
                  source_range=[source.lo, source.hi], parents=[r.ident for r in parents],
                  output=ids, input_bytes=read, output_bytes=written, obsolete=obsolete,
                  tombstones_gc=dropped)
        return read

    def choose(self, level):
        runs = self.levels[level]
        oldest = min(runs, key=lambda r: (r.born, r.ident))
        if self.picks[level] - oldest.born >= 32:
            return oldest, self.overlaps(level, oldest), "age"
        if self.policy == "roundrobin":
            cursor = self.cursor[level]
            first = min(runs, key=lambda r: (r.lo <= cursor, r.lo, r.ident))
            return first, self.overlaps(level, first), self.policy
        misses = sorted(k for k in self.window if k is not None) if self.policy == "heat" else []
        chosen = None
        best = None
        for run in runs:
            others = self.overlaps(level, run)
            other_bytes = sum(r.size for r in others)
            if self.policy == "overlap":
                priority = other_bytes / run.size
            else:
                gain = 0
                for r in others:
                    lo, hi = max(run.lo, r.lo), min(run.hi, r.hi)
                    if self.policy == "heat":
                        gain += bisect_right(misses, hi) - bisect_left(misses, lo)
                    else:
                        gain += hi - lo + 1
                priority = -gain / (run.size + other_bytes)
            rank = (priority, run.ident)
            if best is None or rank < best:
                best = rank
                chosen = (run, others, self.policy)
        return chosen

    def tick(self, grant):
        self.credit += grant
        self.stats["grant"] += grant
        while len(self.levels[0]) > 4 or len(self.levels[1]) > 12:
            level = int(len(self.levels[1]) > 3 * len(self.levels[0]))
            source, parents, reason = self.choose(level)
            cost = source.size + sum(r.size for r in parents)
            if cost > self.credit:
                self.stats["deferred"] += 1
                break
            self.cursor[level] = source.hi
            self.stats["pick_" + reason] += 1
            self.emit("pick", level=level, source=source.ident, reason=reason,
                      credit=self.credit, input_bytes=cost, waited=self.picks[level] - source.born)
            self.credit -= self.merge(level, source, "online", parents)

    def drain(self):
        self.flush("drain")
        for level in (0, 1):
            while self.levels[level]:
                source = min(self.levels[level], key=lambda r: r.ident)
                self.merge(level, source, "drain")
        runs = self.levels[2]
        read = sum(run.size for run in runs)
        items = [(key, record) for run in runs for key, record in run.data.items()
                 if record[1] is not None]
        self.levels[2] = []
        self.install(2, items)
        self.stats["canonical_read"] = read
        self.stats["canonical_write"] = len(items) * WIDTH
        self.stats["tombstones_gc"] += read // WIDTH - len(items)
        self.emit("canonical", input_bytes=read, output_bytes=len(items) * WIDTH,
                  tombstones_gc=read // WIDTH - len(items), files=len(self.levels[2]))
