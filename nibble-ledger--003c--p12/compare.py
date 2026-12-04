"""Reconcile two fixed-length files by record position, declared field and byte."""
import argparse
from pathlib import Path
import shutil
import sys
import tempfile

from ledger import field_value, read_layout


def checked_value(layout, field, record_bytes, number, side):
    try:
        return field_value(layout, field, record_bytes, number)
    except ValueError as exc:
        raise ValueError(f'{side}: {exc}') from exc


def layout_gaps(fields, length):
    start = 0
    for field in fields:
        if start < field.offset:
            yield range(start, field.offset)
        start = field.offset + field.width
    if start < length:
        yield range(start, length)


def compare_record(layout, fields, gaps, number, before, after, report):
    base = (number - 1) * layout.length
    declared = 0
    for field in fields:
        first = field.offset
        end = first + field.width
        previous = checked_value(layout, field, before, number, 'before')
        if before[first:end] == after[first:end]:
            continue
        current = checked_value(layout, field, after, number, 'after')
        old_sign = before[end - 1] & 15
        new_sign = after[end - 1] & 15
        print(f'record {number} | {field.name} [{base + first},{base + end}) | '
              f'{previous} -> {current} | sign {old_sign:X} -> {new_sign:X}', file=report)
        for i in range(first, end):
            if before[i] != after[i]:
                print(f'  byte {base + i}: {before[i]:02X} -> {after[i]:02X}', file=report)
                declared += 1

    undeclared = 0
    if before != after:
        for gap in gaps:
            if before[gap.start:gap.stop] == after[gap.start:gap.stop]:
                continue
            for i in gap:
                if before[i] != after[i]:
                    print(f'record {number} | undeclared byte {base + i}: '
                          f'{before[i]:02X} -> {after[i]:02X}', file=report)
                    undeclared += 1
    return declared, undeclared


def compare(layout, original, candidate, report):
    fields = sorted(layout.fields, key=lambda field: field.offset)
    gaps = tuple(layout_gaps(fields, layout.length))
    records = changes = declared = undeclared = 0
    while True:
        before = original.read(layout.length)
        after = candidate.read(layout.length)
        if not before and not after:
            break
        records += 1
        if len(before) != layout.length or len(after) != layout.length:
            raise ValueError(f'record {records}: expected {layout.length} bytes in each file, '
                             f'got before={len(before)} after={len(after)}; alignment is required')
        in_fields, outside = compare_record(layout, fields, gaps, records, before, after, report)
        changes += int(before != after)
        declared += in_fields
        undeclared += outside
    print(f'records={records} changed_records={changes} changed_bytes={declared + undeclared} '
          f'declared={declared} undeclared={undeclared}', file=report)
    return bool(changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layout', type=Path)
    parser.add_argument('original', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    try:
        layout = read_layout(args.layout)
        with args.original.open('rb') as src, args.candidate.open('rb') as dst:
            # A malformed final record must not leave a valid-looking partial comparison.
            with tempfile.TemporaryFile(mode='w+', encoding='utf-8') as report:
                different = compare(layout, src, dst, report)
                report.seek(0)
                shutil.copyfileobj(report, sys.stdout)
    except (ValueError, OSError) as exc:
        parser.exit(2, f'nibble-ledger compare: {exc}\n')
    return int(different)


if __name__ == '__main__':
    sys.exit(main())
