"""Persistent byte FM index. The sentinel is separate from the 256 byte values."""
from array import array
import hashlib
import os
from pathlib import Path
import struct
import sys
from tempfile import NamedTemporaryFile
import zlib

MAGIC = b"BWTSHF1\0"
HEADER = struct.Struct("<8s5I")  # text bytes, rank stride, sample stride, primary, alphabet
DIGEST_SIZE = 32
MAX_PAYLOAD = 128 * 1024 * 1024  # maximum allowed uncompressed record, in bytes
UINT_MAX = 2**32 - 1


class InvalidIndex(ValueError):
    """The index is truncated, inconsistent or unsupported."""


def suffix_array(data):
    """Prefix doubling on integer ranks. Keep one offset per suffix."""
    n = len(data) + 1
    ranks = [b + 1 for b in data] + [0]
    order = list(range(n))
    width = 1
    while width < n:
        def key(i):
            return ranks[i], ranks[i + width] if i + width < n else -1

        order.sort(key=key)
        next_ranks = [0] * n
        previous = key(order[0])
        group = 0
        for i in order[1:]:
            current = key(i)
            if current != previous:
                group += 1
                previous = current
            next_ranks[i] = group
        if group == n - 1:
            break
        ranks = next_ranks
        width *= 2
    return order


def _uint_bytes(values):
    if sys.byteorder == "little":
        return values.tobytes()
    other = values[:]
    other.byteswap()
    return other.tobytes()


def _uints(blob):
    values = array("I")
    values.frombytes(blob)
    if sys.byteorder != "little":
        values.byteswap()
    return values


def _payload_size(n, k, s, alphabet):
    return n + 1 + 4 * (((n + 1) // k + 1) * alphabet + n // s + 1)


class FMIndex:
    def __init__(self, last, primary, k, s, alphabet, checks, sample_rows):
        self.last = last
        self.primary = primary
        self.rank_stride = k
        self.sample_stride = s
        self.alphabet = alphabet
        self.columns = {symbol: i for i, symbol in enumerate(alphabet)}
        self.checks = checks
        self.sample_rows = sample_rows
        self.samples = {row: i * s for i, row in enumerate(sample_rows)}
        self.first = {}
        start = 1  # the suffix consisting of the sentinel sorts first
        for symbol in alphabet:
            self.first[symbol] = start
            start += last.count(symbol) - (symbol == 0)

    @property
    def size(self):
        return len(self.last) - 1

    @classmethod
    def build(cls, data, k=64, s=16):
        if not (1 <= k <= UINT_MAX and 1 <= s <= UINT_MAX):
            raise ValueError("strides must be positive 32-bit integers")
        alphabet = bytes(sorted(set(data)))
        if _payload_size(len(data), k, s, len(alphabet)) > MAX_PAYLOAD:
            raise ValueError("index exceeds the 128 MiB decoded record limit")
        order = suffix_array(data)
        primary = order.index(0)
        last = bytes(data[i - 1] if i else 0 for i in order)
        sample_rows = array("I", [0]) * (len(data) // s + 1)
        for row, offset in enumerate(order):
            if offset % s == 0:
                sample_rows[offset // s] = row
        del order
        columns = {symbol: i for i, symbol in enumerate(alphabet)}
        counts = [0] * len(alphabet)
        checks = array("I", counts)
        for row, symbol in enumerate(last):
            if row != primary:
                counts[columns[symbol]] += 1
            if (row + 1) % k == 0:
                checks.extend(counts)
        return cls(last, primary, k, s, alphabet, checks, sample_rows)

    def rank(self, symbol, end):
        """Count real bytes equal to symbol in last[0:end]."""
        column = self.columns.get(symbol)
        if column is None:
            return 0
        block = end // self.rank_stride
        start = block * self.rank_stride
        extra = self.last.count(symbol, start, end)
        if symbol == 0 and start <= self.primary < end:
            extra -= 1
        return self.checks[block * len(self.alphabet) + column] + extra

    def interval(self, pattern, trace=None):
        lo, hi = 0, len(self.last)
        for symbol in reversed(pattern):
            previous = (lo, hi)
            if symbol in self.first:
                base = self.first[symbol]
                lo, hi = base + self.rank(symbol, lo), base + self.rank(symbol, hi)
            else:
                lo = hi = 0
            if trace is not None:
                trace.append(dict(byte=f"{symbol:02x}", before=previous, after=(lo, hi)))
            if lo == hi:
                break
        return lo, hi

    def count(self, pattern):
        lo, hi = self.interval(pattern)
        return hi - lo

    def lf(self, row):
        if row == self.primary:
            return 0
        symbol = self.last[row]
        return self.first[symbol] + self.rank(symbol, row)

    def offset(self, row):
        steps = 0
        while row not in self.samples:
            row = self.lf(row)
            steps += 1
        return self.samples[row] + steps

    def locate(self, pattern):
        lo, hi = self.interval(pattern)
        return sorted(self.offset(row) for row in range(lo, hi))

    def validate(self):
        """Check every rank checkpoint and suffix sample, in O(rows + table size)."""
        n = self.size
        if not (0 <= self.primary <= n and self.last[self.primary] == 0):
            raise InvalidIndex("invalid sentinel row")
        if len(self.samples) != len(self.sample_rows) or self.sample_rows[0] != self.primary:
            raise InvalidIndex("invalid suffix samples")
        actual = set(self.last)
        if self.last.count(0) == 1:
            actual.remove(0)
        if bytes(sorted(actual)) != self.alphabet:
            raise InvalidIndex("inconsistent alphabet")
        counts = [0] * len(self.alphabet)
        mapping = array("I", [0]) * (n + 1)
        table_offset = 0
        for row in range(n + 2):
            if row % self.rank_stride == 0:
                for count in counts:
                    if self.checks[table_offset] != count:
                        raise InvalidIndex("invalid rank checkpoint")
                    table_offset += 1
            if row == n + 1:
                break
            if row != self.primary:
                symbol = self.last[row]
                column = self.columns[symbol]
                mapping[row] = self.first[symbol] + counts[column]
                counts[column] += 1
        row = self.primary
        for step in range(n + 1):
            offset = (-step) % (n + 1)
            if offset % self.sample_stride == 0 and self.sample_rows[offset // self.sample_stride] != row:
                raise InvalidIndex("suffix sample disagrees with LF cycle")
            row = mapping[row]
            if row == self.primary and step != n:
                raise InvalidIndex("BWT contains a short LF cycle")
        if row != self.primary:
            raise InvalidIndex("incomplete LF cycle")

    def save(self, path):
        header = HEADER.pack(MAGIC, self.size, self.rank_stride, self.sample_stride,
                             self.primary, len(self.alphabet))
        payload = self.last + _uint_bytes(self.checks) + _uint_bytes(self.sample_rows)
        body = zlib.compress(payload)
        digest = hashlib.sha256(header + body).digest()
        path = Path(path)
        temp_name = None
        try:
            with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                temp_name = stream.name
                stream.write(header)
                stream.write(body)
                stream.write(digest)
            os.replace(temp_name, path)
        finally:
            if temp_name is not None:
                Path(temp_name).unlink(missing_ok=True)

    @classmethod
    def load(cls, path):
        with open(path, "rb") as stream:
            header = stream.read(HEADER.size)
            if len(header) != HEADER.size:
                raise InvalidIndex("truncated header")
            magic, n, k, s, primary, width = HEADER.unpack(header)
            if magic != MAGIC or not k or not s or primary > n or width > min(256, n):
                raise InvalidIndex("unsupported or invalid header")
            expected = _payload_size(n, k, s, width)
            if expected > MAX_PAYLOAD:
                raise InvalidIndex("decoded record exceeds 128 MiB")
            # zlib's worst-case deflate expansion for its default encoder is < 0.1% + 13.
            max_body = expected + expected // 1000 + 32
            file_size = os.fstat(stream.fileno()).st_size
            body_size = file_size - HEADER.size - DIGEST_SIZE
            if not 0 < body_size <= max_body:
                raise InvalidIndex("invalid compressed record size")
            body = stream.read(body_size)
            digest = stream.read(DIGEST_SIZE)
        if hashlib.sha256(header + body).digest() != digest:
            raise InvalidIndex("index checksum mismatch")
        try:
            inflater = zlib.decompressobj()
            decoded = inflater.decompress(body, expected + 1)
        except zlib.error as exc:
            raise InvalidIndex("invalid compressed data") from exc
        if len(decoded) != expected or not inflater.eof or inflater.unused_data:
            raise InvalidIndex("invalid decoded record length")
        last = decoded[:n + 1]
        symbols = set(last)
        if last.count(0) == 1 and last[primary] == 0:
            symbols.remove(0)
        alphabet = bytes(sorted(symbols))
        if len(alphabet) != width:
            raise InvalidIndex("record alphabet differs from header")
        boundary = n + 1 + 4 * ((n + 1) // k + 1) * width
        checks = _uints(memoryview(decoded)[n + 1:boundary])
        sample_rows = _uints(memoryview(decoded)[boundary:])
        index = cls(last, primary, k, s, alphabet, checks, sample_rows)
        index.validate()
        return index
