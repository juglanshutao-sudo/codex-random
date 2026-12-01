"""Build, validate and query a restart-indexed sorted dictionary."""
import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import struct
import sys
from tempfile import NamedTemporaryFile
import zlib

HEADER = struct.Struct('<4sBIII')
U32 = struct.Struct('<I')
U16 = struct.Struct('<H')
PAIR = struct.Struct('<HH')


def build(words, step, front):
    if not 1 <= step <= 0xffffffff:
        raise ValueError('interval must be between 1 and 4294967295')
    offsets, records = bytearray(), bytearray()
    previous = None
    count = 0
    for index, word in enumerate(words):
        if previous is not None and previous >= word:
            raise ValueError('words must be strictly increasing')
        if len(word) > 65535:
            raise ValueError('word exceeds 65535 bytes')
        shared = 0
        if index % step == 0:
            offsets += U32.pack(len(records))
        elif front:
            for a, b in zip(previous, word):
                if a != b:
                    break
                shared += 1
        suffix = word[shared:]
        records += PAIR.pack(shared, len(suffix)) if front else U16.pack(len(word))
        records += suffix
        if len(records) > 0xffffffff or index >= 0xffffffff:
            raise ValueError('dictionary exceeds 32-bit format')
        previous, count = word, index + 1
    payload = bytes(offsets + records)
    prefix = struct.pack('<4sBII', b'LXR1', int(front), step, count)
    crc = zlib.crc32(payload, zlib.crc32(prefix))
    return prefix + U32.pack(crc) + payload


@dataclass
class Cost:
    probes: int = 0
    sequential: int = 0
    encoded_bytes: int = 0
    restored_bytes: int = 0


class Lexicon:
    def __init__(self, data):
        if len(data) < HEADER.size:
            raise ValueError('truncated header')
        magic, mode, self.step, self.count, checksum = HEADER.unpack_from(data)
        if magic != b'LXR1' or mode not in (0, 1) or not self.step:
            raise ValueError('invalid format header')
        self.front = bool(mode)
        self.groups = (self.count + self.step - 1) // self.step
        self.start = HEADER.size + self.groups * U32.size
        if self.start > len(data):
            raise ValueError('truncated directory')
        if zlib.crc32(memoryview(data)[HEADER.size:], zlib.crc32(data[:13])) != checksum:
            raise ValueError('checksum mismatch')
        self.data = data
        previous, pos = None, self.start
        for i in range(self.count):
            restart = i % self.step == 0
            if restart and self.offset(i // self.step) != pos:
                raise ValueError('invalid restart directory')
            word, pos = self.record(pos, b'' if restart else previous)
            if previous is not None and previous >= word:
                raise ValueError('unordered dictionary')
            previous = word
        if pos != len(data):
            raise ValueError('extra record bytes')

    def offset(self, group):
        return self.start + U32.unpack_from(self.data, HEADER.size + 4 * group)[0]

    def record(self, pos, previous):
        fields = PAIR if self.front else U16
        if pos + fields.size > len(self.data):
            raise ValueError('truncated record header')
        if self.front:
            shared, size = PAIR.unpack_from(self.data, pos)
        else:
            shared, size = 0, U16.unpack_from(self.data, pos)[0]
        start = pos + fields.size
        end = start + size
        if end > len(self.data) or shared > len(previous) or shared + size > 65535:
            raise ValueError('invalid record lengths')
        return previous[:shared] + self.data[start:end], end

    def lookup(self, target):
        cost = Cost()
        lo, hi, best = 0, self.groups, None
        while lo < hi:
            mid = (lo + hi) // 2
            pos = self.offset(mid)
            key, end = self.record(pos, b'')
            cost.probes += 1
            cost.encoded_bytes += 4 + end - pos
            cost.restored_bytes += len(key)
            if key == target:
                return mid * self.step, cost
            if key < target:
                best = (mid, key, end)
                lo = mid + 1
            else:
                hi = mid
        if best:
            group, key, pos = best
            first = group * self.step
            for i in range(first + 1, min(first + self.step, self.count)):
                key, end = self.record(pos, key)
                cost.sequential += 1
                cost.encoded_bytes += end - pos
                cost.restored_bytes += len(key)
                if key == target:
                    return i, cost
                if key > target:
                    break
                pos = end
        return None, cost


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    create = sub.add_parser('build')
    create.add_argument('source', type=Path)
    create.add_argument('index', type=Path)
    create.add_argument('--interval', type=int, default=16)
    create.add_argument('--plain', action='store_true')
    query = sub.add_parser('get')
    query.add_argument('index', type=Path)
    query.add_argument('terms', nargs='+')
    args = parser.parse_args()
    if args.action == 'build':
        data = args.source.read_text(encoding='utf-8')
        words = sorted({t.encode('utf-8') for t in data.splitlines()})
        blob = build(words, args.interval, not args.plain)
        if args.source.resolve() == args.index.resolve():
            raise ValueError('input and output paths must differ')
        with NamedTemporaryFile(dir=args.index.parent, delete=False) as tmp:
            path = Path(tmp.name)
        try:
            path.write_bytes(blob)
            path.replace(args.index)
        finally:
            path.unlink(missing_ok=True)
        print(json.dumps(dict(words=len(words), bytes=len(blob))))
    else:
        index = Lexicon(args.index.read_bytes())
        for term in args.terms:
            rank, cost = index.lookup(term.encode('utf-8'))
            print(json.dumps(dict(term=term, rank=rank, **asdict(cost)), ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(str(error))
