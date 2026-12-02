"""Read a contiguous Esri main file without consulting a sidecar."""
import os
import struct


class FormatError(ValueError):
    def __init__(self, code, offset, record=None):
        super().__init__(code)
        self.code = code
        self.offset = offset
        self.record = record


def integers(data, endian):
    return struct.unpack(endian + 'i' * (len(data) // 4), data)


TYPES = {0, 1, 3, 5, 8, 11, 13, 15, 18, 21, 23, 25, 28, 31}


def read_header(source):
    header = source.read(100)
    if len(header) != 100:
        raise FormatError('short_header', len(header))
    if integers(header[:4], '>')[0] != 9994:
        raise FormatError('file_code', 0)
    if integers(header[28:32], '<')[0] != 1000:
        raise FormatError('version', 28)
    kind = integers(header[32:36], '<')[0]
    if kind not in TYPES:
        raise FormatError('header_shape_type', 32)
    size = os.fstat(source.fileno()).st_size
    if integers(header[24:28], '>')[0] * 2 != size:
        raise FormatError('declared_file_size', 24)
    return header, size, kind


def entries(source, size, kind):
    offset = 100
    number = 1
    while offset < size:
        source.seek(offset)
        raw = source.read(8)
        if len(raw) != 8:
            raise FormatError('record_header_incomplete', offset, number)
        ordinal, words = integers(raw, '>')
        if ordinal != number:
            raise FormatError('record_sequence', offset, number)
        if words < 2 or offset + 8 + 2 * words > size:
            raise FormatError('record_length', offset + 4, number)
        body = offset + 8
        shape_raw = source.read(4)
        if len(shape_raw) != 4:
            raise FormatError('shape_incomplete', body, number)
        shape, = integers(shape_raw, '<')
        if shape not in {0, kind}:
            raise FormatError('record_shape_type', body, number)
        check_layout(source, body, words * 2, shape, number)
        yield offset // 2, words
        offset += 8 + words * 2
        number += 1


def check_layout(source, body, length, shape, number):
    if shape in (0, 1, 11, 21):
        sizes = {0: (4,), 1: (20,), 11: (28, 36), 21: (28,)}
        if length not in sizes[shape]:
            raise FormatError('point_or_null_layout', body, number)
        return
    multi = shape in (8, 18, 28)
    minimum = 40 if multi else 44
    if length < minimum:
        raise FormatError('geometry_prefix', body, number)
    source.seek(body + 36)
    raw = source.read(minimum - 36)
    if len(raw) != minimum - 36:
        raise FormatError('geometry_prefix', body, number)
    counts = integers(raw, '<')
    parts = 0 if multi else counts[0]
    points = counts[-1]
    if parts < 0 or points < 0 or parts > points or (not multi and bool(parts) != bool(points)):
        raise FormatError('geometry_counts', body + 36, number)
    xy_end = minimum + parts * (8 if shape == 31 else 4) + points * 16
    series = 16 + 8 * points
    required = xy_end + (series if shape in (13, 15, 18, 31) else 0)
    sizes = (required, required + series) if shape >= 10 else (required,)
    if length not in sizes:
        raise FormatError('coordinate_array_layout', body, number)
    previous = -1
    for position in range(parts):
        address = body + minimum + 4 * position
        index_raw = source.read(4)
        if len(index_raw) != 4:
            raise FormatError('part_start', address, number)
        index, = integers(index_raw, '<')
        if index <= previous or index >= points or (position == 0 and index != 0):
            raise FormatError('part_start', address, number)
        previous = index
    if shape == 31:
        for position in range(parts):
            address = body + minimum + 4 * (parts + position)
            raw = source.read(4)
            if len(raw) != 4 or integers(raw, '<')[0] not in range(6):
                raise FormatError('multipatch_part_type', address, number)
