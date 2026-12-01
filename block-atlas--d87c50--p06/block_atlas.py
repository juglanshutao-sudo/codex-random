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
    return data, (size == len(EOF) and header + extra + tail == EOF)


def scan(source):
    """Return data starts, excluding the implicit origin, and total inflated length."""
    pairs = []
    total = 0
    while True:
        address = source.tell()
        data, terminal = read_member(source)
        if terminal:
            if source.read(1):
                raise FormatError(f'compressed offset {address}: bytes after EOF marker')
            return pairs, total
        if not data:
            raise FormatError(f'compressed offset {address}: unexpected empty member')
        if address:
            pairs.append((address, total))
        total += len(data)
