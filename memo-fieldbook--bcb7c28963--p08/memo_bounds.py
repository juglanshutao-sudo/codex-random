"""Conservative interpretation of dBASE III memo pointers and extents."""

BLOCK = 512
END = b'\x1a\x1a'


def pointer(raw):
    value = raw.strip(b' ')
    if not value:
        return 'blank', None
    if not value.isdigit():
        return 'invalid_pointer', None
    block = int(value)
    if block == 0:
        return 'header_pointer', 0
    return 'reference', block


def extent(data, block, next_block, limit):
    """mmap and bytes both support bounded find. All offsets are half-open."""
    start = block * BLOCK
    end = len(data)
    if start >= end:
        return {'status': 'outside_file', 'start': start}
    if next_block is not None:
        end = min(end, next_block * BLOCK)
    # The two terminator bytes may straddle blocks; inspect both at the cap.
    search_end = min(end, start + limit + len(END))
    at = data.find(END, start, search_end)
    if at >= 0:
        single = data.find(b'\x1a', start, at)
        if single >= 0:
            return {'status': 'ambiguous_terminator', 'start': start, 'end': at,
                    'first_single_at': single, 'pair_at': at}
        return {'status': 'terminated', 'start': start, 'end': at,
                'terminator_end': at + len(END)}
    if search_end < end:
        return {'status': 'scan_limit', 'start': start, 'inspected_end': search_end}
    return {'status': 'unterminated', 'start': start, 'inspected_end': end,
            'boundary': 'next_pointer' if next_block is not None and end == next_block * BLOCK else 'eof'}
