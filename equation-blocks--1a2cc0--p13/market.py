"""Read a Matrix Market coordinate stream without materializing a dense array."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import gzip
import re
import zlib

INTEGER = re.compile(r'[+-]?[0-9]+\Z')
REAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eEdD][+-]?[0-9]+)?\Z')
ARITY = {'pattern': 2, 'integer': 3, 'real': 3, 'complex': 4}
SYMMETRIES = {'general', 'symmetric', 'skew-symmetric', 'hermitian'}


def integer(word):
    if not INTEGER.fullmatch(word):
        raise ValueError(f'invalid integer {word!r}')
    return int(word)


def scalar(word):
    if not REAL.fullmatch(word):
        raise ValueError(f'invalid finite decimal {word!r}')
    try:
        value = Decimal(word.replace('d', 'e').replace('D', 'E'))
    except InvalidOperation as exc:
        raise ValueError('invalid decimal exponent') from exc
    if not value:
        return 0
    if abs(value.as_tuple().exponent) > 10000:
        raise ValueError('exact decimal exponent beyond supported ±10000')
    return Fraction(value)


@dataclass
class Entry:
    real: Fraction = Fraction(0)
    imag: Fraction = Fraction(0)
    had_nonzero: bool = False


def read_market(stream, policy='nonzero'):
    if policy not in {'nonzero', 'stored'}:
        raise ValueError('expected stored or nonzero incidence policy')
    header = stream.readline().lower().split()
    if (len(header) != 5 or header[:3] != ['%%matrixmarket', 'matrix', 'coordinate']
            or header[3] not in ARITY or header[4] not in SYMMETRIES):
        raise ValueError('line 1: expected Matrix Market coordinate matrix with supported field and symmetry')
    field, symmetry = header[-2:]
    if ((symmetry == 'hermitian' and field != 'complex') or
            (field == 'pattern' and symmetry == 'skew-symmetric')):
        raise ValueError('line 1: unsupported Matrix Market field/symmetry combination')
    records = ((n, s.split()) for n, s in enumerate(stream, start=2)
               if s.strip() and not s.lstrip().startswith('%'))
    line_no, size = next(records, (2, []))
    try:
        if len(size) != 3:
            raise ValueError('expected row count, column count, record count')
        rows, cols, declared = map(integer, size)
        if min(rows, cols, declared) < 0 or (symmetry != 'general' and rows != cols):
            raise ValueError('invalid matrix dimensions or record count')
        entries = {}
        count = zeros = 0
        for line_no, words in records:
            count += 1
            if count > declared or len(words) != ARITY[field]:
                raise ValueError('extra record or wrong number of fields')
            r, c = map(integer, words[:2])
            if not 1 <= r <= rows or not 1 <= c <= cols:
                raise ValueError('coordinate outside declared 1-based dimensions')
            if symmetry != 'general' and r < c:
                raise ValueError('non-general storage must use the lower triangle')
            real, imag = 1, 0
            if field == 'integer':
                real = integer(words[2])
            elif field in {'real', 'complex'}:
                real = scalar(words[2])
                if field == 'complex':
                    imag = scalar(words[3])
            if symmetry == 'skew-symmetric' and r == c:
                raise ValueError('skew-symmetric storage must omit the diagonal')
            if symmetry == 'hermitian' and r == c and imag:
                raise ValueError('Hermitian diagonal must be real')
            value = entries.setdefault((r, c), Entry())
            if field != 'pattern':
                value.real += real
                value.imag += imag
            else:
                value.real = 1
            if real or imag:
                value.had_nonzero = True
            else:
                zeros += 1
        if count != declared:
            raise ValueError(f'declared {declared} records but read {count}')
    except ValueError as exc:
        raise ValueError(f'line {line_no}: {exc}') from exc

    pairs = []
    cancelled = 0
    for (r, c), value in sorted(entries.items()):
        if not value.real and not value.imag:
            cancelled += value.had_nonzero
            if policy == 'nonzero':
                continue
        pairs.append([f'r{r}', f'c{c}'])
        if symmetry != 'general' and r != c:
            pairs.append([f'r{c}', f'c{r}'])
    data = dict(equations=[f'r{i+1}' for i in range(rows)], unknowns=[f'c{i+1}' for i in range(cols)], incidence=pairs)
    metadata = dict(format='Matrix Market coordinate', field=field, symmetry=symmetry, policy=policy,
                    dimensions=[rows, cols], records=count, duplicate_records=count-len(entries),
                    explicit_zero_records=zeros, cancelled_coordinates=cancelled,
                    expanded_incidence=len(pairs))
    return data, metadata


def load_market(path, policy):
    opener = gzip.open if path.suffix.lower() == '.gz' else open
    try:
        with opener(path, 'rt', encoding='ascii') as stream:
            return read_market(stream, policy)
    except zlib.error as exc:
        raise ValueError(f'{path.name}: gzip 压缩数据损坏，无法解码 DEFLATE 流') from exc
