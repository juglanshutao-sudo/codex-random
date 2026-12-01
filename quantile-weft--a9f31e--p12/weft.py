"""Static wavelet matrix for signed 64-bit integer sequences."""
import argparse
from array import array
from bisect import bisect_left
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

HEADER = struct.Struct("<4sQQ")
MAGIC = b"QWF1"
SPARSE_MAGIC = b"QWF2"
COUNT = struct.Struct("<Q")
BLOCK = 64  # bytes per rank checkpoint
MIN_VALUE = -(1 << 63)
MAX_VALUE = (1 << 63) - 1


class Plane:
    __slots__ = ("bits", "checkpoints", "zeros")

    def __init__(self, bits, n):
        self.bits = bits
        self.checkpoints = array("Q", [0])
        ones = 0
        for offset in range(0, len(bits), BLOCK):
            chunk = bits[offset:offset + BLOCK]
            ones += int.from_bytes(chunk, "little").bit_count()
            if len(chunk) == BLOCK:
                self.checkpoints.append(ones)
        self.zeros = n - ones

    def rank1(self, end):
        byte, tail = divmod(end, 8)
        block = byte // BLOCK
        whole = self.bits[block * BLOCK:byte]
        rank = self.checkpoints[block] + int.from_bytes(whole, "little").bit_count()
        if tail:
            rank += (self.bits[byte] & ((1 << tail) - 1)).bit_count()
        return rank


def position_type(n):
    for code in ("B", "H", "I", "Q"):
        if n <= 1 << (8 * array(code).itemsize):
            return code
    raise ValueError("sequence length exceeds uint64 format")


def little_bytes(values):
    if sys.byteorder == "little" or values.itemsize == 1:
        return values.tobytes()
    copy = values[:]
    copy.byteswap()
    return copy.tobytes()


def read_array(code, data):
    values = array(code)
    values.frombytes(data)
    if sys.byteorder != "little" and values.itemsize > 1:
        values.byteswap()
    return values


class SparsePlane:
    __slots__ = ("positions", "rare_bit", "zeros")

    def __init__(self, positions, rare_bit, n):
        self.positions = positions
        self.rare_bit = rare_bit
        self.zeros = n - len(positions) if rare_bit else len(positions)

    @classmethod
    def from_dense(cls, plane, n, code):
        rare_bit = int(plane.zeros >= n - plane.zeros)
        positions = array(code)
        for i, byte in enumerate(plane.bits):
            mask = byte if rare_bit else byte ^ 255
            if i == len(plane.bits) - 1 and n % 8:
                mask &= (1 << (n % 8)) - 1
            while mask:
                lowest = mask & -mask
                positions.append(8 * i + lowest.bit_length() - 1)
                mask ^= lowest
        return cls(positions, rare_bit, n)

    def rank1(self, end):
        occurrences = bisect_left(self.positions, end)
        return occurrences if self.rare_bit else end - occurrences


def adapt_planes(planes, n):
    # Compare exact file sizes, including the tag on every QWF2 plane.
    code = position_type(n)
    size = array(code).itemsize
    savings = [len(p.bits) - COUNT.size - min(p.zeros, n - p.zeros) * size for p in planes]
    if sum(max(0, s) for s in savings) <= len(planes):
        return planes
    return [SparsePlane.from_dense(p, n, code) if s > 0 else p
            for p, s in zip(planes, savings)]


def read_plane(raw, start, limit, n, adaptive):
    tag = 0
    if adaptive:
        if start >= limit:
            raise ValueError("truncated plane tag")
        tag = raw[start]
        start += 1
    if tag == 0:
        end = start + (n + 7) // 8
        if end > limit:
            raise ValueError("index length mismatch")
        bits = bytes(raw[start:end])
        if n % 8 and bits[-1] >> (n % 8):
            raise ValueError("nonzero tail padding in index")
        return Plane(bits, n), end
    if tag not in (1, 2):
        raise ValueError("unknown plane tag")
    if start + COUNT.size > limit:
        raise ValueError("truncated sparse length")
    amount, = COUNT.unpack_from(raw, start)
    start += COUNT.size
    code = position_type(n)
    end = start + array(code).itemsize * amount
    if end > limit or amount > n // 2:
        raise ValueError("invalid sparse length")
    positions = read_array(code, raw[start:end])
    if positions and positions[-1] >= n:
        raise ValueError("sparse position outside range")
    if any(positions[i - 1] >= positions[i] for i in range(1, len(positions))):
        raise ValueError("sparse positions must be strictly increasing")
    return SparsePlane(positions, tag - 1, n), end


class Matrix:
    __slots__ = ("n", "keys", "planes")

    def __init__(self, n, keys, planes):
        self.n, self.keys, self.planes = n, keys, planes

    @classmethod
    def build(cls, values, storage="auto"):
        if storage not in ("auto", "packed"):
            raise ValueError("storage must be auto or packed")
        seq = array("q")
        for value in values:
            if type(value) is not int or not MIN_VALUE <= value <= MAX_VALUE:
                raise ValueError("input value must be a signed 64-bit integer")
            seq.append(value)
        keys = array("q", sorted(set(seq)))
        lookup = {value: i for i, value in enumerate(keys)}
        codes = [lookup[value] for value in seq]
        n = len(seq)
        del seq, lookup
        planes = []
        for bit in reversed(range(max(0, len(keys) - 1).bit_length())):
            packed = bytearray((n + 7) // 8)
            zero, one = [], []
            mask = 1 << bit
            for i, code in enumerate(codes):
                if code & mask:
                    packed[i >> 3] |= 1 << (i & 7)
                    one.append(code)
                else:
                    zero.append(code)
            zero.extend(one)
            codes = zero
            del one
            planes.append(Plane(bytes(packed), n))
        return cls(n, keys, adapt_planes(planes, n) if storage == "auto" else planes)

    def check_range(self, left, right):
        if not (type(left) is int and type(right) is int and 0 <= left <= right <= self.n):
            raise ValueError(f"position range must satisfy 0 <= left <= right <= {self.n}")

    def _walk(self, left, right, number, mode, steps):
        """kth tracks residual k; lt and eq follow a fixed compressed code."""
        answer = code = 0
        for shift, plane in zip(reversed(range(len(self.planes))), self.planes):
            a, b = plane.rank1(left), plane.rank1(right)
            zeros = right - left - (b - a)
            branch = int(number >= zeros) if mode == "kth" else (number >> shift) & 1
            new_left, new_right = ((plane.zeros + a, plane.zeros + b) if branch
                                   else (left - a, right - b))
            residual = number - zeros if mode == "kth" and branch else number
            if mode == "lt" and branch:
                answer += zeros
            if steps is not None:
                step = dict(bit=shift, interval=[left, right], rank1=[a, b],
                            zeros_here=zeros, zeros_total=plane.zeros, branch=branch,
                            next=[new_left, new_right])
                if mode == "kth":
                    step["k_before_after"] = [number, residual]
                elif mode == "lt":
                    step["smaller_so_far"] = answer
                steps.append(step)
            code = (code << 1) | branch
            left, right, number = new_left, new_right, residual
        if mode == "kth":
            return self.keys[code]
        return right - left if mode == "eq" else answer

    def kth(self, left, right, k, steps=None):
        self.check_range(left, right)
        if type(k) is not int or not 0 <= k < right - left:
            raise ValueError("k must satisfy 0 <= k < right - left")
        return self._walk(left, right, k, "kth", steps)

    def lt(self, left, right, upper, steps=None):
        self.check_range(left, right)
        if type(upper) is not int:
            raise ValueError("value bound must be an integer")
        code = bisect_left(self.keys, upper)
        if code == 0 or code == len(self.keys):
            result = 0 if code == 0 else right - left
            if steps is not None:
                steps.append(dict(bound=upper, insertion_code=code, short_circuit=result))
            return result
        return self._walk(left, right, code, "lt", steps)

    def count(self, left, right, low, high, steps=None):
        self.check_range(left, right)
        if type(low) is not int or type(high) is not int or low > high:
            raise ValueError("value range must be integers with low <= high")
        total = 0
        for sign, bound in ((1, high), (-1, low)):
            substeps = [] if steps is not None else None
            amount = self.lt(left, right, bound, substeps)
            total += sign * amount
            if steps is not None:
                steps.append(dict(bound=bound, sign=sign, count_lt=amount, steps=substeps))
        return total

    def rank(self, end, value, steps=None):
        self.check_range(0, end)
        if type(value) is not int:
            raise ValueError("rank value must be an integer")
        code = bisect_left(self.keys, value)
        if code == len(self.keys) or self.keys[code] != value:
            if steps is not None:
                steps.append(dict(value=value, absent=True))
            return 0
        return self._walk(0, end, code, "eq", steps)

    def encode(self):
        adaptive = any(isinstance(p, SparsePlane) for p in self.planes)
        magic = SPARSE_MAGIC if adaptive else MAGIC
        parts = [HEADER.pack(magic, self.n, len(self.keys)), little_bytes(self.keys)]
        for p in self.planes:
            if isinstance(p, SparsePlane):
                parts.extend((bytes([1 + p.rare_bit]), COUNT.pack(len(p.positions)),
                              little_bytes(p.positions)))
            else:
                if adaptive:
                    parts.append(b"\0")
                parts.append(p.bits)
        body = b"".join(parts)
        return body + hashlib.sha256(body).digest()

    @classmethod
    def decode(cls, data):
        if len(data) < HEADER.size + 32:
            raise ValueError("truncated index")
        raw = memoryview(data)
        magic, n, sigma = HEADER.unpack_from(raw)
        if magic not in (MAGIC, SPARSE_MAGIC) or sigma > n or (n > 0 and sigma == 0):
            raise ValueError("invalid index header")
        levels = max(0, sigma - 1).bit_length()
        width = (n + 7) // 8
        start = HEADER.size + 8 * sigma
        limit = len(data) - 32
        if start > limit or (magic == MAGIC and limit != start + levels * width):
            raise ValueError("index length mismatch")
        if hashlib.sha256(raw[:-32]).digest() != raw[-32:]:
            raise ValueError("index checksum mismatch")
        keys = read_array("q", raw[HEADER.size:start])
        if any(keys[i - 1] >= keys[i] for i in range(1, sigma)):
            raise ValueError("index dictionary must be strictly increasing")
        planes = []
        for _ in range(levels):
            plane, start = read_plane(raw, start, limit, n, magic == SPARSE_MAGIC)
            planes.append(plane)
        if start != limit:
            raise ValueError("index length mismatch")
        if magic == SPARSE_MAGIC and not any(isinstance(p, SparsePlane) for p in planes):
            raise ValueError("QWF2 requires a sparse plane")
        result = cls(n, keys, planes)
        result._check_codes()
        return result

    def _check_codes(self):
        # Each nonempty leaf must name a key; every key in the dictionary occurs.
        pending = [(0, 0, self.n, 0)] if self.n else []
        leaves = 0
        while pending:
            depth, left, right, code = pending.pop()
            if depth == len(self.planes):
                if code >= len(self.keys):
                    raise ValueError("index uses an unknown dictionary code")
                leaves += 1
                continue
            p = self.planes[depth]
            a, b = p.rank1(left), p.rank1(right)
            if right - b > left - a:
                pending.append((depth + 1, left - a, right - b, 2 * code))
            if b > a:
                pending.append((depth + 1, p.zeros + a, p.zeros + b, 2 * code + 1))
        if leaves != len(self.keys):
            raise ValueError("index has unused dictionary keys")

    def stats(self):
        dense = [p for p in self.planes if isinstance(p, Plane)]
        sparse = [p for p in self.planes if isinstance(p, SparsePlane)]
        position_bytes = sum(len(p.positions) * p.positions.itemsize for p in sparse)
        return dict(length=self.n, distinct=len(self.keys), levels=len(self.planes),
                    format="QWF2" if sparse else "QWF1", sparse_levels=len(sparse),
                    position_bytes=position_bytes,
                    dictionary_bytes=8 * len(self.keys),
                    bitvector_bytes=sum(len(p.bits) for p in dense) + position_bytes,
                    rank_directory_bytes=sum(len(p.checkpoints) * p.checkpoints.itemsize
                                             for p in dense))


def save_atomic(path, data):
    path = Path(path)
    temp = tempfile.NamedTemporaryFile(dir=path.parent, prefix=".qwf-", delete=False)
    try:
        with temp:
            temp.write(data)
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def values_from(stream):
    for line_no, line in enumerate(stream, 1):
        for token in line.split():
            try:
                yield int(token, 10)
            except ValueError as exc:
                raise ValueError(f"input line {line_no}: invalid integer {token!r}") from exc


QUERIES = {"kth": ("left", "right", "k"), "lt": ("left", "right", "upper"),
           "count": ("left", "right", "low", "high"), "rank": ("end", "value")}


def query(index, op, args, explain):
    if op not in QUERIES or len(args) != len(QUERIES[op]):
        raise ValueError("unknown query or wrong number of arguments")
    steps = [] if explain else None
    result = dict(op=op, answer=getattr(index, op)(*args, steps=steps))
    if explain:
        result.update(arguments=dict(zip(QUERIES[op], args)), steps=steps)
    return result


def emit(value):
    print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    build = sub.add_parser("build", help="read whitespace-delimited integers; '-' reads stdin")
    build.add_argument("input")
    build.add_argument("index")
    build.add_argument("--storage", choices=("auto", "packed"), default="auto",
                       help="auto chooses the smaller encoding; packed always writes QWF1")
    for op in (*QUERIES, "batch", "info"):
        cmd = sub.add_parser(op)
        cmd.add_argument("index")
        for name in QUERIES.get(op, ()):
            cmd.add_argument(name, type=int)
        if op != "info":
            cmd.add_argument("--explain", action="store_true")
    opts = parser.parse_args()
    try:
        if opts.op == "build":
            target = Path(opts.index)
            if opts.input == "-":
                if target.exists() and os.path.samestat(target.stat(), os.fstat(sys.stdin.fileno())):
                    raise ValueError("input and index must be different files")
                index = Matrix.build(values_from(sys.stdin), opts.storage)
            else:
                if target.exists() and target.samefile(opts.input):
                    raise ValueError("input and index must be different files")
                with open(opts.input, encoding="utf-8") as source:
                    index = Matrix.build(values_from(source), opts.storage)
            data = index.encode()
            save_atomic(opts.index, data)
            emit(dict(**index.stats(), file_bytes=len(data)))
            return
        data = Path(opts.index).read_bytes()
        index = Matrix.decode(data)
        file_bytes = len(data)
        del data
        if opts.op == "info":
            emit(dict(**index.stats(), file_bytes=file_bytes))
        elif opts.op == "batch":
            for line_no, line in enumerate(sys.stdin, 1):
                parts = line.split()
                if parts:
                    try:
                        emit(query(index, parts[0], [int(x) for x in parts[1:]], opts.explain))
                    except ValueError as exc:
                        raise ValueError(f"batch line {line_no}: {exc}") from exc
        else:
            emit(query(index, opts.op, [getattr(opts, k) for k in QUERIES[opts.op]], opts.explain))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"weft: {exc}\n")


if __name__ == "__main__":
    main()
