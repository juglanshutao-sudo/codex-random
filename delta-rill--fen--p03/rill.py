"""Delta Rill DRL1 timestamp encoder, decoder and command-line interface."""
import argparse
from dataclasses import dataclass
from pathlib import Path
import os
import struct
import sys
import tempfile


LIMIT = (1 << 64) - 1
CODECS = {"leb": 0, "rice": 1, "hybrid": 2}
LEB_BLOCK = 255
HEADER = struct.Struct(">4sBI")


@dataclass
class Budget:
    common: int = 0
    config: int = 0
    tags: int = 0
    payload_bits: int = 0
    pad_bits: int = 0
    escaped_blocks: int = 0

    @property
    def total_bytes(self):
        return self.common + self.config + self.tags + (self.payload_bits + self.pad_bits) // 8


def leb_bytes(value):
    output = bytearray()
    while value >= 128:
        output.append((value & 127) | 128)
        value >>= 7
    output.append(value)
    return output


def read_leb(data, offset):
    total = 0
    for group in range(10):
        if offset >= len(data):
            raise ValueError("truncated LEB value")
        digit = data[offset]
        offset += 1
        total |= (digit & 127) << (7 * group)
        if digit < 128:
            if total > LIMIT or (group and digit == 0):
                raise ValueError("non-canonical or overflowing LEB value")
            return total, offset
    raise ValueError("LEB value exceeds u64")


def best_parameter(deltas):
    best_cost = None
    best_k = 0
    for k in range(min(63, max(deltas).bit_length()) + 1):
        fixed = len(deltas) * (k + 1)
        if best_cost is not None and fixed >= best_cost:
            break
        cost = fixed + sum(value >> k for value in deltas)
        if best_cost is None or cost < best_cost:
            best_k, best_cost = k, cost
    return best_k, best_cost


def rice_payload(deltas, k):
    word = 0
    width = 0
    mask = (1 << k) - 1
    for value in deltas:
        size = 1 + k + (value >> k)
        word = (word << size) | (1 << k) | (value & mask)
        width += size
    padding = (-width) % 8
    return (word << padding).to_bytes((width + padding) // 8, "big"), padding


class BitReader:
    def __init__(self, data, offset):
        self.data = data
        self.bit = offset * 8

    def get(self, width):
        if self.bit + width > len(self.data) * 8:
            raise ValueError("truncated Rice payload")
        value = 0
        while width:
            pos, bit = divmod(self.bit, 8)
            take = min(width, 8 - bit)
            value = (value << take) | ((self.data[pos] >> (8 - bit - take)) & ((1 << take) - 1))
            self.bit += take
            width -= take
        return value

    def rice(self, k):
        quotient = 0
        while not self.get(1):
            quotient += 1
            if quotient > LIMIT >> k:
                raise ValueError("Rice quotient exceeds u64")
        return (quotient << k) | self.get(k)

    def align(self):
        if self.get((-self.bit) % 8):
            raise ValueError("nonzero Rice padding")
        return self.bit // 8


def encode(stamps, codec="rice", block_size=32):
    if codec not in CODECS or not 1 <= block_size <= 4096:
        raise ValueError("codec or block size is invalid (1..4096)")
    if len(stamps) > 0xffffffff:
        raise ValueError("count exceeds u32")
    if any(type(t) is not int or not 0 <= t <= LIMIT for t in stamps):
        raise ValueError("timestamps must be unsigned 64-bit integers")
    deltas = [b - a for a, b in zip(stamps, stamps[1:])]
    if any(d < 0 for d in deltas):
        raise ValueError("timestamps must be nondecreasing")
    out = bytearray(HEADER.pack(b"DRL1", CODECS[codec], len(stamps)))
    if stamps:
        out.extend(stamps[0].to_bytes(8, "big"))
    budget = Budget(common=len(out))
    if codec == "leb":
        for delta in deltas:
            out.extend(leb_bytes(delta))
        budget.payload_bits = 8 * (len(out) - budget.common)
    else:
        out.extend(block_size.to_bytes(2, "big"))
        budget.config = 2
        for start in range(0, len(deltas), block_size):
            block = deltas[start:start + block_size]
            k, cost = best_parameter(block)
            leb_cost = 8 * sum(max(1, (value.bit_length() + 6) // 7) for value in block)
            if codec == "hybrid" and leb_cost < (cost + 7) // 8 * 8:
                k = LEB_BLOCK
                encoded = b"".join(leb_bytes(value) for value in block)
                cost, pad = leb_cost, 0
                budget.escaped_blocks += 1
            else:
                encoded, pad = rice_payload(block, k)
            out.append(k)
            out.extend(encoded)
            budget.tags += 1
            budget.payload_bits += cost
            budget.pad_bits += pad
    assert budget.total_bytes == len(out)
    return bytes(out), budget


def decode(data):
    if len(data) < HEADER.size:
        raise ValueError("truncated header")
    magic, mode, count = HEADER.unpack_from(data)
    if magic != b"DRL1" or mode not in CODECS.values():
        raise ValueError("unknown DRL1 format")
    offset = HEADER.size
    stamps = []
    if count:
        if offset + 8 > len(data):
            raise ValueError("truncated first timestamp")
        stamps = [int.from_bytes(data[offset:offset + 8], "big")]
        offset += 8
    block_size = 1
    if mode:
        if offset + 2 > len(data):
            raise ValueError("truncated block size")
        block_size = int.from_bytes(data[offset:offset + 2], "big")
        offset += 2
        if not 1 <= block_size <= 4096:
            raise ValueError("invalid block size")
    while len(stamps) < count:
        reader = None
        if mode:
            if offset >= len(data):
                raise ValueError("missing block tag")
            k = data[offset]
            offset += 1
            if k <= 63:
                reader = BitReader(data, offset)
            elif mode != CODECS["hybrid"] or k != LEB_BLOCK:
                raise ValueError("invalid block tag")
        for _ in range(min(block_size, count - len(stamps))):
            if reader is not None:
                delta = reader.rice(k)
            else:
                delta, offset = read_leb(data, offset)
            value = stamps[-1] + delta
            if value > LIMIT:
                raise ValueError("decoded timestamp exceeds u64")
            stamps.append(value)
        if reader is not None:
            offset = reader.align()
    if offset != len(data):
        raise ValueError("trailing bytes")
    return stamps


def read_text(path):
    stamps = []
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.partition("#")[0].strip()
        if line:
            digits = line.lstrip("0") or "0"
            if not line.isascii() or not line.isdecimal() or len(digits) > 20 or int(digits) > LIMIT:
                raise ValueError(f"line {lineno}: expected a decimal u64 timestamp")
            stamps.append(int(digits))
    return stamps


def write_atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    enc = commands.add_parser("encode", help="text timestamps to a DRL1 file")
    enc.add_argument("input", type=Path)
    enc.add_argument("output", type=Path)
    enc.add_argument("--codec", choices=CODECS, default="rice")
    enc.add_argument("--block", type=int, default=32)
    dec = commands.add_parser("decode", help="DRL1 file to one timestamp per line")
    dec.add_argument("input", type=Path)
    dec.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError("choose separate input and output paths")
        if args.command == "encode":
            data, _ = encode(read_text(args.input), args.codec, args.block)
        else:
            data = "".join(f"{v}\n" for v in decode(args.input.read_bytes())).encode()
        write_atomic(args.output, data)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
