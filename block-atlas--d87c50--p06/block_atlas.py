"""Recover and query BGZF block boundaries in local files."""
import struct
import zlib

EOF = bytes.fromhex('1f8b08040000000000ff0600424302001b0003000000000000000000')
LIMIT = 65536


class FormatError(ValueError):
    """The archive or index violates its declared binary format."""


def read_member(source):
    """Read one member at the current compressed position and bound its inflation."""
    start = source.tell()

    def fail(message):
        raise FormatError(f'compressed offset {start}: {message}')

    def take(size):
        data = source.read(size)
        if len(data) != size:
            fail('truncated member or missing EOF marker')
        return data

    header = take(12)
    if header[:4] != b'\x1f\x8b\x08\x04':
        fail('expected BGZF gzip header with FEXTRA')
    extra = take(int.from_bytes(header[10:], 'little'))
    cursor = 0
    size = None
    while cursor < len(extra):
        if cursor + 4 > len(extra):
            fail('incomplete extra subfield header')
        tag, length = struct.unpack_from('<2sH', extra, cursor)
        cursor += 4
        if cursor + length > len(extra):
            fail('extra subfield exceeds XLEN')
        if tag == b'BC':
            if length != 2 or size is not None:
                fail('invalid or duplicate BC field')
            size = 1 + struct.unpack_from('<H', extra, cursor)[0]
        cursor += length
    if size is None or size < 12 + len(extra) + 8 + 2:
        fail('missing BC field or invalid BSIZE')
    tail = take(size - 12 - len(extra))
    expected_crc, expected_len = struct.unpack_from('<II', tail, len(tail) - 8)
    inflater = zlib.decompressobj(-15)
    try:
        data = inflater.decompress(tail[:-8], LIMIT + 1)
    except zlib.error as exc:
        fail(f'invalid DEFLATE stream ({exc})')
    if len(data) > LIMIT or not inflater.eof or inflater.unused_data:
        fail('expanded size exceeds BGZF limit or DEFLATE boundary disagrees with BSIZE')
    if len(data) != expected_len:
        fail('ISIZE mismatch')
    if zlib.crc32(data) != expected_crc:
        fail('CRC32 mismatch')
    return data


def next_data(source, end):
    """Advance over integrity-checked empty members to the next payload or final marker."""
    while (address := source.tell()) < end:
        data = read_member(source)
        if source.tell() > end:
            raise FormatError(f'compressed offset {address}: member overlaps final EOF marker')
        if data:
            return address, data
    return end, b''


def scan(source):
    """Return data starts, excluding the implicit origin, and total inflated length."""
    end = find_marker(source)
    source.seek(0)
    pairs = []
    total = 0
    while True:
        address, data = next_data(source, end)
        if not data:
            return pairs, total
        if total:
            pairs.append((address, total))
        total += len(data)


def encode_index(pairs):
    return struct.pack('<Q', len(pairs)) + b''.join(struct.pack('<QQ', *pair) for pair in pairs)


def load_index(index, marker_address):
    import os

    header = index.read(8)
    if len(header) != 8:
        raise FormatError('index missing 64-bit entry count')
    count, = struct.unpack('<Q', header)
    if os.fstat(index.fileno()).st_size != 8 + 16 * count:
        raise FormatError('index length disagrees with entry count')
    pairs = [(0, 0)]
    for _ in range(count):
        compressed, absolute = struct.unpack('<QQ', index.read(16))
        if compressed <= pairs[-1][0] or absolute <= pairs[-1][1] or compressed > marker_address:
            raise FormatError('index boundaries must increase within the archive')
        pairs.append((compressed, absolute))
    return pairs


def find_marker(source):
    length = source.seek(0, 2)
    if length < len(EOF):
        raise FormatError('missing canonical EOF marker')
    pos = source.seek(length - len(EOF))
    if source.read(len(EOF)) != EOF:
        raise FormatError('missing canonical EOF marker')
    return pos


def verify(source, index):
    end = find_marker(source)
    claimed = load_index(index, end)[1:]
    source.seek(0)
    actual, total = scan(source)
    if claimed and claimed[-1] == (end, total):
        claimed.pop()
    if claimed != actual:
        raise FormatError('index boundaries disagree with this archive')
    return len(actual), total


def extract(source, index, offset, length, output):
    from bisect import bisect_right

    if min(offset, length) < 0:
        raise FormatError('offset and length must be nonnegative')
    end = find_marker(source)
    pairs = load_index(index, end)
    row = bisect_right(pairs, offset, key=lambda pair: pair[1]) - 1
    address, absolute = pairs[row]
    source.seek(address)
    remain = length
    while True:
        address, data = next_data(source, end)
        if data and row and (row >= len(pairs) or pairs[row] != (address, absolute)):
            raise FormatError('index disagrees at a crossed block boundary')
        skip = offset - absolute
        if skip > len(data):
            raise FormatError('requested offset exceeds the indexed data')
        chunk = data[skip:skip + remain]
        output.write(chunk)
        remain -= len(chunk)
        if not remain:
            return
        if not data:
            raise FormatError('requested interval extends beyond EOF')
        offset += len(chunk)
        absolute += len(data)
        row += 1


def publish(path, producer):
    import os
    import tempfile

    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.block-atlas-', delete=False) as f:
        temporary = f.name
    try:
        with open(temporary, 'wb') as output:
            producer(output)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def reject_alias(output, *inputs):
    if output.exists() and any(output.samefile(item) for item in inputs):
        raise FormatError('output path aliases an input file')


def main():
    import argparse
    import shutil
    import sys
    import tempfile
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    build = commands.add_parser('index', help='validate an archive and rebuild its .gzi')
    check = commands.add_parser('verify', help='validate every block against the supplied index')
    read = commands.add_parser('slice', help='extract exactly LENGTH bytes starting at OFFSET')
    for cmd in (build, check, read):
        cmd.add_argument('archive', type=Path)
        cmd.add_argument('-i', '--index', type=Path, help='sidecar path (default ARCHIVE.gzi)')
    read.add_argument('offset', type=int)
    read.add_argument('length', type=int)
    read.add_argument('-o', '--output', type=Path, help='write atomically to this path (default stdout)')
    args = parser.parse_args()
    location = args.index or Path(str(args.archive) + '.gzi')
    try:
        with args.archive.open('rb') as source:
            if args.action == 'index':
                reject_alias(location, args.archive)
                pairs, total = scan(source)
                publish(location, lambda f: f.write(encode_index(pairs)))
                print(f'{len(pairs)} entries, {total} uncompressed bytes', file=sys.stderr)
                return 0
            with location.open('rb') as index:
                if args.action == 'verify':
                    count, total = verify(source, index)
                    print(f'verified {count} entries, {total} uncompressed bytes')
                elif args.output:
                    reject_alias(args.output, args.archive, location)
                    publish(args.output, lambda out: extract(source, index, args.offset, args.length, out))
                else:
                    with tempfile.TemporaryFile() as tmp:
                        extract(source, index, args.offset, args.length, tmp)
                        tmp.seek(0)
                        shutil.copyfileobj(tmp, sys.stdout.buffer)
        return 0
    except (FormatError, OSError) as exc:
        print(f'block-atlas: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
