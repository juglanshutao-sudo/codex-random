"""32-bit portable Roaring row sets. Python 3.10+, standard library."""
from bisect import bisect_left, bisect_right
from itertools import accumulate, chain
import struct

LIMIT = 1 << 32
WIDTH = 1 << 16
WORD = (1 << 64) - 1
NO_RUN = 12346
WITH_RUN = 12347


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Array:
    kind = "array"

    def __init__(self, values):
        self.values = tuple(values)
        self.size = len(self.values)

    def __iter__(self):
        return iter(self.values)

    def rank(self, x):
        return bisect_right(self.values, x)

    def select(self, k):
        return self.values[k]

    def bits(self):
        raw = bytearray(8192)
        for v in self.values:
            raw[v >> 3] |= 1 << (v & 7)
        return int.from_bytes(raw, "little")

    def wire(self):
        return struct.pack(f"<{self.size}H", *self.values)


def positions(bits):
    while bits:
        bit = bits & -bits
        yield bit.bit_length() - 1
        bits ^= bit


class Bitmap:
    kind = "bitmap"

    def __init__(self, value):
        self.value = value
        self.size = value.bit_count()

    def __iter__(self):
        for i, (word,) in enumerate(struct.iter_unpack("<Q", self.wire())):
            for low in positions(word):
                yield 64 * i + low

    def rank(self, x):
        return (self.value & ((1 << (x + 1)) - 1)).bit_count()

    def select(self, k):
        for i, (word,) in enumerate(struct.iter_unpack("<Q", self.wire())):
            count = word.bit_count()
            if k < count:
                for _ in range(k):
                    word &= word - 1
                return i * 64 + (word & -word).bit_length() - 1
            k -= count
        raise IndexError("ordinal outside bitmap")

    def bits(self):
        return self.value

    def wire(self):
        return self.value.to_bytes(8192, "little")


class Runs:
    kind = "run"

    def __init__(self, spans):
        self.spans = tuple(spans)
        self.starts = tuple(a for a, _ in self.spans)
        self.prefix = tuple(accumulate((b - a for a, b in self.spans), initial=0))
        self.size = self.prefix[-1]

    def __iter__(self):
        for start, end in self.spans:
            yield from range(start, end)

    def rank(self, x):
        i = bisect_right(self.starts, x) - 1
        if i < 0:
            return 0
        a, b = self.spans[i]
        return self.prefix[i] + min(x + 1, b) - a

    def select(self, k):
        i = bisect_right(self.prefix, k) - 1
        return self.starts[i] + k - self.prefix[i]

    def bits(self):
        bits = 0
        for a, b in self.spans:
            bits |= ((1 << (b - a)) - 1) << a
        return bits

    def wire(self):
        return (struct.pack("<H", len(self.spans)) +
                b"".join(struct.pack("<HH", a, b - a - 1) for a, b in self.spans))


def from_bits(bits):
    """Choose run only if its payload is strictly smaller than the default."""
    n = bits.bit_count()
    starts = bits & ~(bits << 1)
    run_count = starts.bit_count()
    if 2 + 4 * run_count < min(2 * n, 8192):
        ends = bits & ~(bits >> 1)
        return Runs((a, b + 1) for a, b in zip(positions(starts), positions(ends)))
    if n <= 4096:
        return Array(positions(bits))
    return Bitmap(bits)


def combine_runs(left, right, op):
    """Sweep paired boundaries without expanding runs. Intervals are half-open and may end at WIDTH."""
    left_edges = chain.from_iterable(left.spans)
    right_edges = chain.from_iterable(right.spans)
    sentinel = WIDTH + 1
    a, b = next(left_edges, sentinel), next(right_edges, sentinel)
    in_left = in_right = False
    start = None
    spans = []
    while a != sentinel or b != sentinel:
        x = min(a, b)
        # Apply simultaneous edges together so adjacent output spans coalesce.
        if x == a:
            in_left = not in_left
            a = next(left_edges, sentinel)
        if x == b:
            in_right = not in_right
            b = next(right_edges, sentinel)
        if op == "and":
            included = in_left and in_right
        elif op == "or":
            included = in_left or in_right
        else:
            included = in_left and not in_right
        if included and start is None:
            start = x
        elif not included and start is not None:
            spans.append((start, x))
            start = None

    result = Runs(spans)
    if 2 + 4 * len(spans) < min(2 * result.size, 8192):
        return result
    if result.size <= 4096:
        return Array(result)
    return Bitmap(result.bits())


def combine(left, right, op):
    if isinstance(left, Runs) and isinstance(right, Runs):
        return combine_runs(left, right, op)
    if isinstance(left, Array) and isinstance(right, Array):
        a, b = set(left), set(right)
        values = a & b if op == "and" else (a | b if op == "or" else a - b)
        return from_bits(Array(values).bits())
    if op == "and" and (isinstance(left, Array) or isinstance(right, Array)):
        small, other = (left, right) if isinstance(left, Array) else (right, left)
        raw = other.bits().to_bytes(8192, "little")
        return from_bits(Array(x for x in small if raw[x >> 3] & (1 << (x & 7))).bits())
    a, b = left.bits(), right.bits()
    return from_bits(a & b if op == "and" else (a | b if op == "or" else a & ~b))


class RowSet:
    def __init__(self, entries):
        self.entries = dict(entries)
        self.keys = tuple(sorted(self.entries))
        self.prefix = tuple(accumulate((self.entries[k].size for k in self.keys), initial=0))

    @classmethod
    def from_rows(cls, rows):
        buckets = {}
        for row in rows:
            require(isinstance(row, int) and 0 <= row < LIMIT, "row outside uint32")
            key, low = divmod(row, WIDTH)
            if key not in buckets:
                buckets[key] = set()
            buckets[key].add(low)
        return cls((k, from_bits(Array(v).bits())) for k, v in buckets.items())

    def __iter__(self):
        for key in self.keys:
            for low in self.entries[key]:
                yield key * WIDTH + low

    @property
    def size(self):
        return self.prefix[-1]

    def rank(self, x):
        require(0 <= x < LIMIT, "rank argument outside uint32")
        key, low = divmod(x, WIDTH)
        i = bisect_left(self.keys, key)
        local = self.entries[key].rank(low) if key in self.entries else 0
        return self.prefix[i] + local

    def select(self, k):
        require(0 <= k < self.size, "ordinal outside set")
        i = bisect_right(self.prefix, k) - 1
        key = self.keys[i]
        return key * WIDTH + self.entries[key].select(k - self.prefix[i])

    def count(self, start, end):
        require(0 <= start <= end <= LIMIT, "invalid half-open range")
        return (self.rank(end - 1) if end else 0) - (self.rank(start - 1) if start else 0)

    def operation(self, other, op):
        require(op in ("and", "or", "diff"), "unknown set operation")
        keys = self.entries.keys()
        if op == "and":
            keys = keys & other.entries.keys()
        elif op == "or":
            keys = keys | other.entries.keys()
        result = {}
        for key in keys:
            a, b = self.entries.get(key), other.entries.get(key)
            if a is None or b is None:
                result[key] = a or b
            else:
                merged = combine(a, b, op)
                if merged.size:
                    result[key] = merged
        return RowSet(result)

    def encode(self):
        n = len(self.keys)
        runs = bytearray((n + 7) // 8)
        descriptors = bytearray()
        payloads = []
        for i, key in enumerate(self.keys):
            obj = self.entries[key]
            if isinstance(obj, Runs):
                runs[i // 8] |= 1 << (i % 8)
            descriptors.extend(struct.pack("<HH", key, obj.size - 1))
            payloads.append(obj.wire())
        has_runs = any(runs)
        header = (struct.pack("<I", WITH_RUN | (n - 1) << 16) + runs if has_runs
                  else struct.pack("<II", NO_RUN, n))
        header = bytearray(header) + descriptors
        if not has_runs or n >= 4:
            offset = len(header) + 4 * n
            for payload in payloads:
                header.extend(struct.pack("<I", offset))
                offset += len(payload)
        return bytes(header) + b"".join(payloads)


class Cursor:
    def __init__(self, data):
        self.data = memoryview(data)
        self.pos = 0

    def take(self, n):
        end = self.pos + n
        require(end <= len(self.data), "truncated portable stream")
        region = self.data[self.pos:end]
        self.pos = end
        return region

    def number(self, length):
        return int.from_bytes(self.take(length), "little")


def decode(data):
    c = Cursor(data)
    cookie = c.number(4)
    if cookie == NO_RUN:
        n = c.number(4)
        require(n <= WIDTH, "too many containers")
        flags = None
    else:
        require(cookie & 65535 == WITH_RUN, "unknown portable cookie")
        n = 1 + (cookie >> 16)
        flags = c.take((n + 7) // 8)
    descriptors = list(struct.iter_unpack("<HH", c.take(n * 4)))
    offsets = None
    if flags is None or n >= 4:
        offsets = [v for (v,) in struct.iter_unpack("<I", c.take(4 * n))]
    entries = {}
    last_key = -1
    for i, (key, minus_one) in enumerate(descriptors):
        size = minus_one + 1
        require(key > last_key, "keys must strictly increase")
        last_key = key
        if offsets is not None:
            require(c.pos == offsets[i], "unexpected payload offset")
        if flags is not None and flags[i // 8] & (1 << (i % 8)):
            nr = c.number(2)
            spans = []
            for a, length in struct.iter_unpack("<HH", c.take(4 * nr)):
                end = a + length + 1
                require(end <= WIDTH, "run exceeds uint16 domain")
                require(not spans or a > spans[-1][1], "run spans overlap or touch")
                spans.append((a, end))
            obj = Runs(spans)
        elif size <= 4096:
            values = struct.unpack(f"<{size}H", c.take(size * 2))
            require(all(a < b for a, b in zip(values, values[1:])), "unordered array")
            obj = Array(values)
        else:
            obj = Bitmap(c.number(8192))
        require(obj.size == size, "container cardinality mismatch")
        entries[key] = obj
    require(c.pos == len(data), "trailing bytes after portable set")
    return RowSet(entries)
