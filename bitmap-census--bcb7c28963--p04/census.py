"""Indexed posting sets and exact intersection cardinality. Python 3.10+."""
from dataclasses import asdict, dataclass
import struct

HEADER = struct.Struct("<4sBQII")
ENTRY = struct.Struct("<HBIQ")
U16 = struct.Struct("<H")
U32 = struct.Struct("<I")
WIDTH = 65536
TYPES = ("hybrid", "array", "bitset")


def make_bits(ids, size):
    data = bytearray((size + 7) // 8)
    for value in ids:
        data[value >> 3] |= 1 << (value & 7)
    return data


def encode(ids, universe, mode="hybrid", threshold=4096):
    """Encode unique IDs in [0, universe). An empty universe is allowed."""
    if not 0 <= universe <= 2**32 or mode not in TYPES or not 0 <= threshold <= WIDTH:
        raise ValueError("invalid universe, layout or threshold")
    distinct = set()
    for value in ids:
        if type(value) is not int or not 0 <= value < universe:
            raise ValueError("document IDs must be integers inside the declared universe")
        distinct.add(value)
    values = sorted(distinct)
    if mode != "hybrid":
        payload = (make_bits(values, universe) if mode == "bitset" else
                   b"".join(U32.pack(x) for x in values))
        return HEADER.pack(b"BCN1", TYPES.index(mode), universe, 0, 0) + payload
    groups = {}
    for value in values:
        groups.setdefault(value >> 16, []).append(value & 65535)
    header = HEADER.pack(b"BCN1", 0, universe, threshold, len(groups))
    offset = len(header) + len(groups) * ENTRY.size
    entries, payloads = [], []
    for key, group in groups.items():
        is_bits = len(group) > threshold
        payload = (make_bits(group, WIDTH) if is_bits else
                   b"".join(U16.pack(x) for x in group))
        entries.append(ENTRY.pack(key, is_bits, len(group), offset))
        payloads.append(payload)
        offset += len(payload)
    return b"".join([header, *entries, *payloads])


@dataclass
class Work:
    array16_reads: int = 0
    array32_reads: int = 0
    probe_bytes: int = 0
    scan_bytes: int = 0
    common_chunks: int = 0

    @property
    def payload_bytes(self):
        return 2*self.array16_reads + 4*self.array32_reads + self.probe_bytes + self.scan_bytes

    def metrics(self):
        return {**asdict(self), "payload_bytes": self.payload_bytes}


class Index:
    """Keep a view of the backing bytes. Parse the directory once on open."""
    def __init__(self, buffer):
        self.data = memoryview(buffer)
        try:
            self._parse_directory()
        except ValueError:
            self.data.release()
            raise

    def _parse_directory(self):
        if len(self.data) < HEADER.size:
            raise ValueError("truncated BCN1 header")
        magic, layout, self.universe, self.threshold, groups = HEADER.unpack_from(self.data)
        if magic != b"BCN1" or layout >= len(TYPES) or self.universe > 2**32:
            raise ValueError("unsupported header")
        self.mode = TYPES[layout]
        self.directory = {}
        if self.mode != "hybrid":
            length = len(self.data) - HEADER.size
            if self.threshold or groups:
                raise ValueError("unexpected global representation metadata")
            if self.mode == "array" and (length % 4 or length // 4 > self.universe):
                raise ValueError("invalid uint32 array length")
            if self.mode == "bitset" and length != (self.universe + 7)//8:
                raise ValueError("invalid fixed bitset length")
            return
        offset = HEADER.size + ENTRY.size * groups
        if groups > WIDTH or self.threshold > WIDTH or offset > len(self.data):
            raise ValueError("invalid container directory")
        prev_key = -1
        for i in range(groups):
            key, is_bits, n, start = ENTRY.unpack_from(self.data, HEADER.size + i * ENTRY.size)
            if not prev_key < key or not 0 < n <= min(WIDTH, self.universe - key * WIDTH):
                raise ValueError("invalid key or cardinality")
            if is_bits != int(n > self.threshold) or start != offset:
                raise ValueError("container type or offset mismatch")
            offset += WIDTH // 8 if is_bits else 2*n
            self.directory[key] = (is_bits, start, offset)
            prev_key = key
        if offset != len(self.data):
            raise ValueError("truncated or trailing container payload")

    def chunk(self, key):
        """Return the identified container only. Directory lookup does not decode IDs."""
        typ, start, end = self.directory[key]
        return typ, self.data[start:end]

    def validate(self):
        """Explicit integrity pass for sorted IDs, cardinality and unused bits."""
        if self.mode == "hybrid":
            for i, key in enumerate(self.directory):
                _, _, n, _ = ENTRY.unpack_from(self.data, HEADER.size + i * ENTRY.size)
                bits, payload = self.chunk(key)
                limit = min(WIDTH, self.universe - key * WIDTH)
                if bits:
                    value = int.from_bytes(payload, "little")
                    if value.bit_count() != n or value.bit_length() > limit:
                        raise ValueError("invalid bitmap content")
                else:
                    validate_array(payload, U16, limit)
        elif self.mode == "array":
            validate_array(self.data[HEADER.size:], U32, self.universe)
        elif self.universe % 8 and self.data[-1] >> (self.universe % 8):
            raise ValueError("nonzero padding bits")


def validate_array(payload, fmt, limit):
    previous = -1
    for (value,) in fmt.iter_unpack(payload):
        if not previous < value < limit:
            raise ValueError("unordered, repeated or out-of-range ID")
        previous = value


def array_intersection(a, b, fmt, work):
    size = fmt.size
    if len(a) > len(b):
        a, b = b, a
    na, nb = len(a)//size, len(b)//size
    found = reads = 0
    if not na:
        return 0
    if nb >= na * 32:
        start = 0
        for (x,) in fmt.iter_unpack(a):
            reads += 1
            lo, hi = start, nb
            while lo < hi:
                mid = (lo + hi)//2
                y = fmt.unpack_from(b, mid * size)[0]
                reads += 1
                if y < x:
                    lo = mid + 1
                else:
                    hi = mid
            if lo == nb:
                break
            y = fmt.unpack_from(b, lo * size)[0]
            reads += 1
            found += y == x
            start = lo + int(y == x)
    else:
        xs = (v for (v,) in fmt.iter_unpack(a))
        ys = (v for (v,) in fmt.iter_unpack(b))
        x, y = next(xs), next(ys)
        reads = 2
        while x is not None and y is not None:
            advance_x, advance_y = x <= y, y <= x
            found += x == y
            if advance_x:
                x = next(xs, None)
                reads += x is not None
            if advance_y:
                y = next(ys, None)
                reads += y is not None
    if size == 2:
        work.array16_reads += reads
    else:
        work.array32_reads += reads
    return found


def bit_intersection(a, b, work):
    work.scan_bytes += len(a) + len(b)
    return (int.from_bytes(a, "little") & int.from_bytes(b, "little")).bit_count()


def intersection(left, right, chunk_key=None):
    if left.universe != right.universe or left.mode != right.mode:
        raise ValueError("indexes must share the same universe and layout")
    if chunk_key is not None and not 0 <= chunk_key < WIDTH:
        raise ValueError("chunk key must fit uint16")
    work = Work()
    if left.mode != "hybrid":
        if chunk_key is not None:
            raise ValueError("chunk selection requires hybrid layout")
        a, b = left.data[HEADER.size:], right.data[HEADER.size:]
        count = (bit_intersection(a, b, work) if left.mode == "bitset"
                 else array_intersection(a, b, U32, work))
        return count, work
    if chunk_key is None:
        keys = left.directory.keys() & right.directory.keys()
    else:
        keys = [chunk_key] if chunk_key in left.directory and chunk_key in right.directory else []
    count = 0
    for key in keys:
        at, a = left.chunk(key)
        bt, b = right.chunk(key)
        work.common_chunks += 1
        if at and bt:
            count += bit_intersection(a, b, work)
        elif at or bt:
            bits, ids = (a, b) if at else (b, a)
            for (x,) in U16.iter_unpack(ids):
                count += (bits[x >> 3] >> (x & 7)) & 1
            work.probe_bytes += len(ids)//2
            work.array16_reads += len(ids)//2
        else:
            count += array_intersection(a, b, U16, work)
    return count, work
