"""Lossless framed integer gauge streams, with fixed or blockwise predictor order."""
import argparse
from dataclasses import dataclass
from pathlib import Path
import sys

MAGIC = b"GPK\x01"
MODES = {"delta": 1, "second": 2, "adaptive": 3, "packed": 4}
INT_MIN = -(1 << 31)
INT_MAX = (1 << 31) - 1


def unsigned(value):
    data = bytearray()
    while value >= 128:
        data.append(128 | (value & 127))
        value >>= 7
    data.append(value)
    return data


def signed(value):
    return unsigned(2 * value if value >= 0 else -2 * value - 1)


def read_unsigned(data, pos, max_value):
    value = 0
    for shift in range(0, max_value.bit_length(), 7):
        if pos >= len(data):
            raise ValueError("truncated integer")
        byte = data[pos]
        pos += 1
        value |= (byte & 127) << shift
        if byte < 128:
            if (shift and byte == 0) or value > max_value:
                raise ValueError("noncanonical or out-of-range integer")
            return value, pos
    raise ValueError("overlong integer")


def read_signed(data, pos):
    # Worst case second difference of three int32 samples has magnitude 2*(2^32-1).
    code, pos = read_unsigned(data, pos, 4 * ((1 << 32) - 1))
    return (code >> 1) ^ -(code & 1), pos


def check_sample(value):
    if type(value) is not int or not INT_MIN <= value <= INT_MAX:
        raise ValueError("sample outside signed int32")


@dataclass(frozen=True)
class Accounting:
    header: int
    warmup: int
    selectors: int
    residuals: int
    first_blocks: int
    second_blocks: int

    @property
    def size(self):
        return self.header + self.warmup + self.selectors + self.residuals


def encode(values, mode="adaptive", block=32):
    """Encode an indexable sequence and return (bytes, component accounting)."""
    if mode not in MODES:
        raise ValueError("unknown codec")
    if type(block) is not int or not 1 <= block <= INT_MAX:
        raise ValueError("block must be a positive int32")
    count = len(values)
    if count > INT_MAX:
        raise ValueError("too many samples")
    for value in values:
        check_sample(value)
    output = bytearray(MAGIC)
    output.append(MODES[mode])
    output.extend(unsigned(count))
    switching = mode in ("adaptive", "packed")
    if switching:
        output.extend(unsigned(block))
    header = len(output)
    selectors = 0
    if mode == "packed":
        block_count = (max(0, count - 2) + block - 1) // block
        selectors = (block_count + 7) // 8
        output.extend(bytes(selectors))
    if count >= 1:
        output.extend(signed(values[0]))
    if count >= 2:
        output.extend(signed(values[1] - values[0]))
    warmup = len(output) - header - selectors
    residuals = first_blocks = second_blocks = 0
    for start in range(2, count, block):
        first = bytearray()
        second = bytearray()
        for index in range(start, min(start + block, count)):
            delta = values[index] - values[index - 1]
            if mode != "second":
                first.extend(signed(delta))
            if mode != "delta":
                last_delta = values[index - 1] - values[index - 2]
                second.extend(signed(delta - last_delta))
        if switching:
            order = 1 if len(first) <= len(second) else 2
            if mode == "packed":
                block_index = (start - 2) // block
                output[header + block_index // 8] |= (order - 1) << (block_index % 8)
            else:
                output.append(order)
                selectors += 1
            first_blocks += order == 1
            second_blocks += order == 2
        else:
            order = MODES[mode]
        chosen = first if order == 1 else second
        output.extend(chosen)
        residuals += len(chosen)
    return bytes(output), Accounting(header, warmup, selectors, residuals,
                                     first_blocks, second_blocks)


def decode(data):
    if len(data) < 6 or data[:4] != MAGIC:
        raise ValueError("invalid frame header")
    mode = data[4]
    if mode not in MODES.values():
        raise ValueError("unknown codec")
    count, pos = read_unsigned(data, 5, INT_MAX)
    switching = mode in (MODES["adaptive"], MODES["packed"])
    if switching:
        block, pos = read_unsigned(data, pos, INT_MAX)
        if not block:
            raise ValueError("zero block size")
    else:
        block = max(1, count)
    tag_start = pos
    if mode == MODES["packed"]:
        block_count = (max(0, count - 2) + block - 1) // block
        pos += (block_count + 7) // 8
        if pos > len(data):
            raise ValueError("truncated selector table")
        used_bits = block_count % 8
        if used_bits and data[pos - 1] >> used_bits:
            raise ValueError("nonzero unused selector bits")
    if count > len(data) - pos:
        raise ValueError("sample count exceeds remaining bytes")
    values = []
    order = mode
    for i in range(count):
        if i >= 2 and switching and (i - 2) % block == 0:
            if mode == MODES["packed"]:
                block_index = (i - 2) // block
                tag = data[tag_start + block_index // 8]
                order = 1 + ((tag >> (block_index % 8)) & 1)
            else:
                if pos >= len(data) or data[pos] not in (1, 2):
                    raise ValueError("missing or invalid selector")
                order = data[pos]
                pos += 1
        residual, pos = read_signed(data, pos)
        prediction = values[-1] if i else 0
        if i >= 2 and order == 2:
            prediction += values[-1] - values[-2]
        value = residual + prediction
        check_sample(value)
        values.append(value)
    if pos != len(data):
        raise ValueError("trailing bytes")
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("pack", help="encode one decimal integer per line")
    pack.add_argument("--mode", choices=MODES, default="adaptive")
    pack.add_argument("--block", type=int, default=32)
    unpack = commands.add_parser("unpack", help="decode to one decimal integer per line")
    for command in [pack, unpack]:
        command.add_argument("input", type=Path)
        command.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "pack":
            values = [int(line) for line in args.input.read_text().splitlines()]
            data, _ = encode(values, args.mode, args.block)
        else:
            values = decode(args.input.read_bytes())
            data = "".join(f"{value}\n" for value in values).encode()
        with args.output.open("xb") as stream:
            stream.write(data)
        print(f"{len(values)} samples, {len(data)} bytes written", file=sys.stderr)
    except (OSError, ValueError) as error:
        parser.exit(2, f"gaugepack: {error}\n")


if __name__ == "__main__":
    main()
