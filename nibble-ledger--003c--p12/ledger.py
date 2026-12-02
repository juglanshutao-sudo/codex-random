"""Read or rebuild fixed-length records containing packed decimal fields."""
import argparse
import csv
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from packed import Field, PackedError, SIGNS, decode_field, encode_field


MAX_RECORD = 1 << 20
FIELD_KEYS = {'name', 'offset', 'precision', 'scale', 'signs'}
METADATA = {'record', 'record_hex'}


@dataclass(frozen=True)
class Layout:
    length: int
    fields: tuple


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key {key!r}')
        result[key] = value
    return result


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def read_layout(path):
    spec = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    if not isinstance(spec, dict) or set(spec) != {'record_length', 'fields'}:
        raise ValueError('layout requires exactly record_length and fields')
    length = spec['record_length']
    if not integer(length, 1, MAX_RECORD):
        raise ValueError(f'record_length must be an integer from 1 to {MAX_RECORD}')
    if not isinstance(spec['fields'], list) or not spec['fields']:
        raise ValueError('fields must be a nonempty array')
    fields = []
    names = set(METADATA)
    for index, entry in enumerate(spec['fields'], 1):
        if not isinstance(entry, dict) or set(entry) != FIELD_KEYS:
            raise ValueError(f'field #{index} requires {", ".join(sorted(FIELD_KEYS))}')
        f = Field(**entry)
        if not isinstance(f.name, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', f.name):
            raise ValueError(f'invalid field name at #{index}')
        if f.name in names:
            raise ValueError(f'duplicate or reserved field name {f.name!r}')
        names.add(f.name)
        if not integer(f.precision, 1, 31) or not integer(f.scale, 0, f.precision):
            raise ValueError(f'{f.name}: require 1 ≤ precision ≤ 31 and 0 ≤ scale ≤ precision')
        if not isinstance(f.signs, str) or f.signs not in SIGNS:
            raise ValueError(f'{f.name}: signs must be one of {", ".join(SIGNS)}')
        if not integer(f.offset, 0, length - f.width):
            raise ValueError(f'{f.name}: field outside record of {length} bytes')
        fields.append(f)
    by_offset = sorted(fields, key=lambda f: f.offset)
    for previous, current in zip(by_offset, by_offset[1:]):
        if previous.offset + previous.width > current.offset:
            raise ValueError(f'overlap between {previous.name} and {current.name}')
    return Layout(length, tuple(fields))


def field_value(layout, f, raw, record):
    try:
        return decode_field(f, raw[f.offset:f.offset + f.width])
    except PackedError as error:
        absolute = (record - 1) * layout.length + f.offset
        if error.nibble is not None:
            absolute += error.nibble // 2
            half = 'low' if error.nibble % 2 else 'high'
            raise ValueError(f'record {record}, field {f.name}, byte {absolute} {half}: {error}') from error
        raise ValueError(f'record {record}, field {f.name}, byte {absolute}: {error}') from error


def decode(layout, source, target):
    writer = csv.writer(target, lineterminator='\n')
    writer.writerow(['record', 'record_hex', *(f.name for f in layout.fields)])
    record = 0
    while raw := source.read(layout.length):
        record += 1
        if len(raw) != layout.length:
            missing = (record - 1) * layout.length + len(raw)
            raise ValueError(f'record {record} truncated at byte {missing}: expected {layout.length}, got {len(raw)}')
        values = [field_value(layout, f, raw, record) for f in layout.fields]
        writer.writerow([record, raw.hex().upper(), *values])
    return record


def rebuild(layout, row, record):
    if 'record' in row and row['record'] != str(record):
        raise ValueError(f'record {record}: unexpected record column {row["record"]!r}')
    has_base = 'record_hex' in row
    if has_base:
        raw = row['record_hex']
        if len(raw) != 2 * layout.length or not re.fullmatch('[A-Fa-f0-9]+', raw):
            raise ValueError(f'record {record}: record_hex requires {2 * layout.length} hex digits')
        data = bytearray.fromhex(raw)
    else:
        data = bytearray(layout.length)
    for f in layout.fields:
        end = f.offset + f.width
        sign = None
        if has_base:
            field_value(layout, f, data, record)
            sign = format(data[end - 1] & 15, 'X')
        try:
            data[f.offset:end] = encode_field(f, row[f.name], sign)
        except PackedError as error:
            raise ValueError(f'record {record}, field {f.name}: {error}') from error
    return data


def encode(layout, source, target):
    csv.field_size_limit(2 * MAX_RECORD)
    reader = csv.reader(source, strict=True)
    header = next(reader, [])
    fields = {f.name for f in layout.fields}
    if (len(set(header)) != len(header) or not fields <= set(header)
            or set(header) - fields - METADATA):
        raise ValueError(f'invalid CSV header: require {", ".join(f.name for f in layout.fields)}; '
                         'optional record, record_hex')
    record = 0
    for record, values in enumerate(reader, 1):
        if len(values) != len(header):
            raise ValueError(f'record {record}: expected {len(header)} CSV columns, got {len(values)}')
        target.write(rebuild(layout, dict(zip(header, values)), record))
    return record


def audit(layout, source, target):
    """Stream at most one fault per invalid field and a final count record."""
    def emit(data):
        target.write(json.dumps(data, ensure_ascii=False) + '\n')

    records = bad_records = bad_fields = tail_bytes = 0
    while raw := source.read(layout.length):
        record = records + 1
        if len(raw) != layout.length:
            tail_bytes = len(raw)
            emit({'kind': 'truncated', 'record': record, 'bytes_present': tail_bytes,
                  'first_missing_offset': records * layout.length + tail_bytes})
            break
        records += 1
        field_count = 0
        for field in layout.fields:
            start = field.offset
            try:
                decode_field(field, raw[start:start + field.width])
            except PackedError as error:
                nibble = error.nibble
                offset = (record - 1) * layout.length + start + nibble // 2
                emit({'kind': 'field', 'record': record, 'field': field.name, 'byte': offset,
                      'half': 'low' if nibble % 2 else 'high', 'reason': str(error)})
                field_count += 1
        bad_fields += field_count
        bad_records += bool(field_count)
    emit({'kind': 'summary', 'complete_records': records, 'bad_records': bad_records,
          'bad_fields': bad_fields, 'trailing_bytes': tail_bytes})
    return records, bool(bad_fields or tail_bytes)


@contextmanager
def atomic_output(path, binary):
    options = {} if binary else {'encoding': 'utf-8', 'newline': ''}
    temp = tempfile.NamedTemporaryFile(mode='wb' if binary else 'w', dir=path.parent,
                                       prefix='.nibble-ledger-', delete=False, **options)
    try:
        with temp:
            yield temp
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def convert(mode, layout_path, source_path, target_path):
    if target_path.exists() and not target_path.is_file():
        raise ValueError('output must be a regular file')
    for path in (layout_path, source_path):
        if (target_path.resolve() == path.resolve()
                or (target_path.exists() and target_path.samefile(path))):
            raise ValueError('output must differ from the input and layout paths')
    layout = read_layout(layout_path)
    binary_output = mode == 'encode'
    options = {'encoding': 'utf-8-sig', 'newline': ''} if binary_output else {}
    with source_path.open('r' if binary_output else 'rb', **options) as source:
        with atomic_output(target_path, binary_output) as target:
            operation = {'encode': encode, 'decode': decode, 'audit': audit}[mode]
            return operation(layout, source, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['decode', 'encode', 'audit'])
    parser.add_argument('layout', type=Path, help='JSON record layout')
    parser.add_argument('input', type=Path, help='binary for audit/decode, UTF-8 CSV for encode')
    parser.add_argument('output', type=Path, help='destination replaced on success')
    args = parser.parse_args()
    try:
        count = convert(args.mode, args.layout, args.input, args.output)
    except (ValueError, OSError, csv.Error, RuntimeError) as error:
        parser.exit(2, f'nibble-ledger: {error}\n')
    if args.mode == 'audit':
        count, damaged = count
        print(f'audit: {count} complete record(s)', file=sys.stderr)
        return int(damaged)
    print(f'{args.mode}: {count} record(s)', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
