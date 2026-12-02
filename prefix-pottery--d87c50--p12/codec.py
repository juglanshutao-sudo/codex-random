"""PPF1 binary frame, MSB-first payload and canonical codebook."""
from collections import Counter
import struct
from zlib import crc32

from pottery import check_cap, check_symbol, optimal_lengths

HEADER = struct.Struct(">4sBHQQI")


def canonical(lengths, cap):
    check_cap(cap)
    codes = {}
    cursor = previous_width = 0
    for symbol in sorted(lengths, key=lambda s: (lengths[s], s)):
        check_symbol(symbol)
        width = lengths[symbol]
        if type(width) is not int or not 1 <= width <= cap:
            raise ValueError("invalid code length or length exceeds cap")
        cursor <<= width - previous_width
        if cursor >= 1 << width:
            raise ValueError("oversubscribed prefix tree")
        codes[symbol] = cursor
        cursor += 1
        previous_width = width
    if len(lengths) == 1:
        if previous_width != 1:
            raise ValueError("a singleton uses the one-bit code 0")
    elif lengths and cursor != 1 << previous_width:
        raise ValueError("incomplete prefix tree")
    return codes


def describe(counts, lengths, codes, cap):
    rows = []
    for symbol, width in sorted(lengths.items()):
        count = counts.get(symbol, 0)
        rows.append(dict(byte=f"{symbol:02x}", count=count, length=width,
                         code=f"{codes[symbol]:0{width}b}", cost_bits=count*width))
    return dict(max_bits=cap, used_max_bits=max(lengths.values(), default=0),
                symbol_count=sum(counts.values()), payload_bits=sum(r["cost_bits"] for r in rows),
                symbols=rows)


def report_frame(counts, lengths, codes, cap, checksum, size):
    info = describe(counts, lengths, codes, cap)
    return dict(info, format="PPF1", header_bytes=HEADER.size + 2*len(lengths),
                padding_bits=(-info["payload_bits"]) % 8, crc32=f"{checksum:08x}", frame_bytes=size)


def pack(data, cap, model=None):
    counts = Counter(data)
    lengths = optimal_lengths(counts if model is None else model, cap)
    codes = canonical(lengths, cap)
    absent = counts.keys() - lengths.keys()
    if absent:
        raise ValueError(f"input byte {min(absent):02x} absent from model")
    bits = sum(count * lengths[s] for s, count in counts.items())
    checksum = crc32(data)
    output = bytearray(HEADER.pack(b"PPF1", cap, len(lengths), len(data), bits, checksum))
    for symbol, width in sorted(lengths.items()):
        output.extend((symbol, width))
    accumulator = buffered = 0
    for symbol in data:
        width = lengths[symbol]
        accumulator = (accumulator << width) | codes[symbol]
        buffered += width
        while buffered >= 8:
            buffered -= 8
            output.append(accumulator >> buffered)
            accumulator &= (1 << buffered) - 1
    if buffered:
        output.append(accumulator << (8 - buffered))
    return bytes(output), report_frame(counts, lengths, codes, cap, checksum, len(output))


def unpack(packet):
    if len(packet) < HEADER.size:
        raise ValueError("truncated header")
    magic, cap, n, size, bits, checksum = HEADER.unpack_from(packet)
    if magic != b"PPF1":
        raise ValueError("unknown frame signature")
    check_cap(cap)
    if n > 256:
        raise ValueError("alphabet exceeds 256 byte values")
    start = HEADER.size + 2*n
    if len(packet) < start:
        raise ValueError("truncated length table")
    if len(packet) - start != (bits + 7) // 8:
        raise ValueError("payload size disagrees with bit count")
    previous = -1
    lengths = {}
    for offset in range(HEADER.size, start, 2):
        symbol, width = packet[offset:offset + 2]
        if symbol <= previous:
            raise ValueError("length table must contain strictly ascending unique bytes")
        lengths[symbol] = width
        previous = symbol
    codes = canonical(lengths, cap)
    if (not n and size) or not size * min(lengths.values(), default=0) <= bits <= size * max(lengths.values(), default=0):
        raise ValueError("inconsistent decoded size and bit count")
    if bits % 8 and packet[-1] & ((1 << (-bits % 8)) - 1):
        raise ValueError("nonzero bit in final padding")
    tree = {}
    for symbol, code in codes.items():
        node = tree
        for shift in range(lengths[symbol]-1, 0, -1):
            node = node.setdefault((code >> shift) & 1, {})
        node[code & 1] = symbol
    output = bytearray()
    node = tree
    for i in range(bits):
        bit = (packet[start + i//8] >> (7 - i%8)) & 1
        node = node.get(bit)
        if node is None:
            raise ValueError("payload traverses an unused prefix")
        if isinstance(node, int):
            output.append(node)
            if len(output) > size:
                raise ValueError("too many decoded symbols")
            node = tree
    if node is not tree:
        raise ValueError("payload ends inside a codeword")
    if len(output) != size or crc32(output) != checksum:
        raise ValueError("decoded length or checksum mismatch")
    return bytes(output), report_frame(Counter(output), lengths, codes, cap, checksum, len(packet))
