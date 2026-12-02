"""Even-origin integer 5/3 lifting. Matrix coordinates and shapes use (row, column)."""
FORMAT = 'lift-pyramid/1'
ORDERED_FORMAT = 'lift-pyramid/2'
AXIS_ORDERS = ('rows-first', 'columns-first')
BANDS = ('LL', 'HL', 'LH', 'HH')


def _predict(even, i):
    return (even[i] + even[min(i+1, len(even)-1)]) // 2


def _update(detail, i):
    left = detail[max(0, i-1)]
    right = detail[min(i, len(detail)-1)]
    return (left + right + 2) // 4


def forward(line):
    even = list(line[::2])
    odd = line[1::2]
    if not odd:
        return even
    detail = [value - _predict(even, i) for i, value in enumerate(odd)]
    low = [value + _update(detail, i) for i, value in enumerate(even)]
    return low + detail


def inverse(line):
    split = (len(line) + 1) // 2
    detail = line[split:]
    if not detail:
        return list(line)
    even = [value - _update(detail, i) for i, value in enumerate(line[:split])]
    pixels = [0] * len(line)
    pixels[::2] = even
    pixels[1::2] = [d + _predict(even, i) for i, d in enumerate(detail)]
    return pixels


def matrix_shape(matrix):
    if not isinstance(matrix, list) or not matrix or not isinstance(matrix[0], list) or not matrix[0]:
        raise ValueError('expected a nonempty rectangular integer matrix')
    width = len(matrix[0])
    for row in matrix:
        if not isinstance(row, list) or len(row) != width or any(type(x) is not int for x in row):
            raise ValueError('expected equal row lengths and integer samples')
    return len(matrix), width


def max_depth(h, w):
    return (max(h, w) - 1).bit_length()


def make_levels(h, w, count):
    if type(count) is not int or not 0 <= count <= max_depth(h, w):
        raise ValueError(f'levels must be between 0 and {max_depth(h,w)}')
    levels = []
    for _ in range(count):
        low_h, low_w = (h+1)//2, (w+1)//2
        levels.append({'shape':[h,w], 'low_shape':[low_h,low_w]})
        h, w = low_h, low_w
    return levels


def _rows(packed, h, w, operation):
    for y in range(h):
        packed[y][:w] = operation(packed[y][:w])


def _cols(packed, h, w, operation):
    for x in range(w):
        column = operation([packed[y][x] for y in range(h)])
        for y, value in enumerate(column):
            packed[y][x] = value


def axis_passes(order):
    if order == 'rows-first':
        return _rows, _cols
    if order == 'columns-first':
        return _cols, _rows
    raise ValueError('unknown axis order')


def analyze(matrix, count=None, maxval=None, axis_order='rows-first'):
    h, w = matrix_shape(matrix)
    levels = make_levels(h, w, max_depth(h,w) if count is None else count)
    packed = [row.copy() for row in matrix]
    first, second = axis_passes(axis_order)
    for level in levels:
        h, w = level['shape']
        first(packed, h, w, forward)
        second(packed, h, w, forward)
    result = {'format':FORMAT, 'levels':levels, 'pgm_maxval':maxval, 'packed':packed}
    if axis_order != 'rows-first':
        result.update(format=ORDERED_FORMAT, axis_order=axis_order)
    return result


def validate(p):
    if not isinstance(p, dict) or p.get('format') not in (FORMAT, ORDERED_FORMAT):
        raise ValueError('unrecognized lift-pyramid format')
    if p['format'] == FORMAT:
        if p.get('axis_order', 'rows-first') != 'rows-first':
            raise ValueError('lift-pyramid/1 requires rows-first')
    elif p.get('axis_order') not in AXIS_ORDERS:
        raise ValueError('lift-pyramid/2 requires an explicit supported axis order')
    h, w = matrix_shape(p.get('packed'))
    levels = p.get('levels')
    if not isinstance(levels, list):
        raise ValueError('missing levels array')
    expected = make_levels(h, w, len(levels))
    for given, correct in zip(levels, expected):
        if given != correct or any(type(x) is not int for pair in given.values() for x in pair):
            raise ValueError('level shapes disagree with packed matrix')
    maxval = p.get('pgm_maxval')
    if maxval is not None and (type(maxval) is not int or not 1 <= maxval <= 65535):
        raise ValueError('invalid PGM maxval')


def synthesize(p, stop=0):
    levels = p['levels']
    if type(stop) is not int or not 0 <= stop <= len(levels):
        raise ValueError(f'scale must be between 0 and {len(levels)}')
    if stop:
        h, w = levels[stop-1]['low_shape']
        pixels = [row[:w] for row in p['packed'][:h]]
    else:
        pixels = [row.copy() for row in p['packed']]
    first, second = axis_passes(p.get('axis_order', 'rows-first'))
    for level in reversed(levels[stop:]):
        h, w = level['shape']
        second(pixels, h, w, inverse)
        first(pixels, h, w, inverse)
    return pixels


def box(p, level, band):
    if not 1 <= level <= len(p['levels']):
        raise ValueError('band level outside pyramid')
    if band not in BANDS:
        raise ValueError('band must be LL, HL, LH or HH (x filter first)')
    info = p['levels'][level-1]
    h, w = info['shape']
    lh, lw = info['low_shape']
    x0, x1 = (0, lw) if band[0] == 'L' else (lw, w)
    y0, y1 = (0, lh) if band[1] == 'L' else (lh, h)
    return y0, y1, x0, x1


def band_values(p, level, band):
    y0, y1, x0, x1 = box(p, level, band)
    if band == 'LL':
        return synthesize(p, level)
    return [row[x0:x1] for row in p['packed'][y0:y1]]


def residual(source, rebuilt):
    h, w = matrix_shape(source)
    if matrix_shape(rebuilt) != (h,w):
        raise ValueError('images have different dimensions')
    errors = [[b-a for a,b in zip(row_a,row_b)] for row_a,row_b in zip(source,rebuilt)]
    return {'shape':[h,w], 'direction':'rebuilt - source', 'changed':sum(x!=0 for row in errors for x in row),
            'sse':sum(x*x for row in errors for x in row), 'max_abs':max(abs(x) for row in errors for x in row),
            'residual':errors}
