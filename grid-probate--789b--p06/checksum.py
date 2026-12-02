"""Across Lite sums operate on original byte ranges, including selected terminators."""


def checksum(data, seed=0):
    value = seed
    for octet in data:
        value = (((value >> 1) | ((value & 1) << 15)) + octet) & 0xffff
    return value


def text_slices(fields, version):
    for field in fields:
        start = field["offset"]
        end = field["nul"]
        if start == end:
            continue
        role = field["role"]
        if role == "notes" and version < (1, 3):
            continue
        yield (start, end if role == "clue" else end+1)


def over_ranges(data, ranges):
    value = 0
    for start, end in ranges:
        value = checksum(memoryview(data)[start:end], value)
    return value


def unmask(data, header, slot):
    mask = b'ICHEATED'
    lo = data[header+16+slot] ^ mask[slot]
    hi = data[header+20+slot] ^ mask[4+slot]
    return lo | hi << 8
