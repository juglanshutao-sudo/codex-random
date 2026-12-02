#!/usr/bin/env python3
"""Index physical page sections in one DSC PostScript file, with original byte offsets."""
import argparse
import hashlib
import mmap
import os
import stat
import json
from pathlib import Path
import re
import sys

EOL = re.compile(rb'\r\n|[\r\n]')
HEADER = re.compile(rb'%!PS-Adobe-\d+\.\d+(?:[ \t].*)?')
SCOPES = {b'Begin' + name: b'End' + name for name in
          (b'Document', b'Resource', b'File', b'ProcSet', b'Font')}
DATA = re.compile(rb'([0-9]+)(?:[ \t]+(ASCII|Hex|Binary))?(?:[ \t]+(Bytes|Lines))?', re.I)
ORDINAL = re.compile(rb'(.+?)[ \t]+([0-9]+)')
UINT = re.compile(rb'[0-9]+')


def read_line(data, pos):
    end = EOL.search(data, pos)
    if end:
        return data[pos:end.start()], end.end()
    return data[pos:], len(data)


class StructureError(Exception):
    def __init__(self, code, offset, message):
        super().__init__(message)
        self.code = code
        self.offset = offset


def unsigned(raw, pos):
    if len(raw.lstrip(b'0')) > 18:
        raise StructureError('integer-overflow', pos, 'integer exceeds the supported 18 decimal digits')
    return int(raw.lstrip(b'0') or b'0')


def page_fields(value, offset):
    found = ORDINAL.fullmatch(value)
    if not found:
        return None, None
    label = found[1]
    if label.startswith(b'('):
        depth = 0
        escaped = False
        for index, byte in enumerate(label):
            if escaped:
                escaped = False
            elif byte == 92:
                escaped = True
            elif byte == 40:
                depth += 1
            elif byte == 41:
                depth -= 1
                if depth == 0 and index != len(label) - 1:
                    return None, None
        if depth or escaped:
            return None, None
    elif re.search(rb'[ \t()]', label):
        return None, None
    return label.decode('latin-1'), unsigned(found[2], offset)


def skip_data(data, pos, start, key, value):
    if key == b'BeginBinary':
        match = UINT.fullmatch(value)
        if not match:
            raise StructureError('bad-count', start, 'expected a nonnegative byte count')
        count, unit, closer = unsigned(value, start), b'bytes', b'%%EndBinary'
    else:
        match = DATA.fullmatch(value)
        if not match:
            raise StructureError('bad-count', start, 'expected count, optional type and optional Bytes or Lines')
        count, unit, closer = unsigned(match[1], start), (match[3] or b'Bytes').lower(), b'%%EndData'
    begin = pos
    if unit == b'lines':
        for _ in range(count):
            end = EOL.search(data, pos)
            if not end:
                raise StructureError('truncated-data', start, 'count exceeds complete lines remaining')
            pos = end.end()
    else:
        pos += count
        if pos > len(data):
            raise StructureError('truncated-data', start, 'count exceeds bytes remaining')
    # Producers may terminate the payload with a separate EOL before the DSC closer.
    separator = EOL.match(data, pos)
    marker = separator.end() if separator else pos
    if marker == pos and pos > 0 and data[pos-1:pos] not in (b'\n', b'\r'):
        raise StructureError('bad-data-end', pos, 'count ends in the middle of a line')
    line, next_pos = read_line(data, marker)
    if line.rstrip(b' \t') != closer:
        raise StructureError('bad-data-end', marker, 'expected ' + closer.decode())
    return next_pos, dict(kind=key.decode(), start=start, payload_start=begin,
                          payload_end=pos, end=next_pos, count=count, unit=unit.decode())


def scan(data):
    pages, diagnostics, scopes, blocks = [], [], [], []
    claims = {'header': None, 'trailer': None}
    trailer = eof = None
    complete = True
    start = 0
    in_header = True

    def note(code, at, message):
        diagnostics.append(dict(code=code, offset=at, message=message))

    def close_page(pos):
        if pages and pages[-1]['end'] is None:
            pages[-1]['end'] = pos

    try:
        first, pos = read_line(data, 0)
        if not HEADER.fullmatch(first):
            raise StructureError('invalid-header', 0, 'expected %!PS-Adobe-N.N at byte zero')
        while pos < len(data):
            start = pos
            line, pos = read_line(data, pos)
            if not line.startswith(b'%%'):
                if not scopes and (not line.startswith(b'%') or line.startswith(b'%!')):
                    in_header = False
                continue
            key, colon, value = line[2:].rstrip(b' \t').partition(b':')
            value = value.strip(b' \t')
            if key in (b'BeginData', b'BeginBinary'):
                pos, block = skip_data(data, pos, start, key, value)
                blocks.append(block)
            elif key in SCOPES:
                scopes.append((SCOPES[key], start))
            elif key in SCOPES.values():
                if not scopes or key != scopes[-1][0]:
                    raise StructureError('scope-mismatch', start, 'unexpected ' + key.decode())
                scopes.pop()
            elif key in (b'EndData', b'EndBinary'):
                raise StructureError('unexpected-data-end', start, 'missing corresponding Begin marker')
            elif scopes:
                continue
            elif key == b'Page' and colon:
                in_header = False
                if trailer is not None:
                    note('page-in-trailer', start, 'page marker occurs after the document trailer')
                    continue
                close_page(start)
                label, ordinal = page_fields(value, start)
                number = len(pages) + 1
                pages.append(dict(physical=number, label=label, ordinal=ordinal, start=start, end=None))
                if label is None:
                    note('malformed-page', start, 'expected a DSC text label and unsigned ordinal')
                elif number != ordinal:
                    note('ordinal-mismatch', start, f'physical position {number}, declared ordinal {ordinal}')
            elif key == b'Trailer' and not colon:
                in_header = False
                if trailer is None:
                    close_page(start)
                    trailer = start
                else:
                    note('duplicate-trailer', start, 'second trailer marker')
            elif key == b'EOF' and not colon:
                eof = start
                close_page(start)
                break
            elif key == b'Pages' and colon:
                section = 'trailer' if trailer is not None else 'header'
                if section == 'header' and not in_header:
                    note('misplaced-pages', start, 'page count outside header or trailer')
                    continue
                if value == b'(atend)' and section == 'header':
                    count = '(atend)'
                elif UINT.fullmatch(value):
                    count = unsigned(value, start)
                else:
                    note('bad-pages', start, 'invalid page count declaration')
                    continue
                if claims[section] is None:
                    claims[section] = dict(value=count, offset=start)
                else:
                    note('duplicate-pages', start, f'multiple {section} declarations')
            elif key in (b'EndComments', b'BeginProlog', b'BeginSetup', b'BeginDefaults'):
                in_header = False
        if scopes:
            raise StructureError('unclosed-scope', scopes[-1][1], 'expected ' + scopes[-1][0].decode())
        if eof is None:
            close_page(len(data))
            note('missing-eof', len(data), 'physical EOF reached before %%EOF')
        elif re.compile(rb'[^ \t\r\n\x04]').search(data, pos):
            note('trailing-content', pos, 'bytes follow the first top-level %%EOF')
    except StructureError as err:
        complete = False
        note(err.code, err.offset, str(err))

    head, tail = claims['header'], claims['trailer']
    declared = head['value'] if head else None
    if declared == '(atend)':
        declared = tail['value'] if tail else None
        if declared is None:
            note('unresolved-atend', head['offset'], 'no numeric trailer declaration')
    elif tail:
        if head and declared != tail['value']:
            note('conflicting-pages', tail['offset'], 'header and trailer counts differ')
        elif not head:
            note('undeclared-atend', tail['offset'], 'trailer count has no header declaration')
            declared = tail['value']
    if not head and not tail and complete:
        note('missing-pages', 0, 'no document page count declaration')
    if declared is not None and complete and declared != len(pages):
        note('count-mismatch', (tail or head)['offset'], f'declared {declared}, indexed {len(pages)}')
    return dict(schema='folio-dsc/1', bytes=len(data), complete=complete, declared_pages=declared,
                declarations=claims, trailer=trailer, eof=eof, pages=pages, blocks=blocks, diagnostics=diagnostics)


def inspect(data, fingerprint=False):
    report = scan(data)
    if fingerprint:
        with memoryview(data) as view:
            for page in report['pages']:
                if page['end'] is not None:
                    page['sha256'] = hashlib.sha256(view[page['start']:page['end']]).hexdigest()
    return report


def inspect_file(path, fingerprint):
    with Path(path).open('rb') as source:
        info = os.fstat(source.fileno())
        if info.st_size and stat.S_ISREG(info.st_mode):
            with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as mapped:
                return inspect(mapped, fingerprint)
        return inspect(source.read(), fingerprint)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', help='PostScript file, or - to read stdin')
    parser.add_argument('--json', action='store_true', help='write the machine-readable report')
    parser.add_argument('--fingerprint', action='store_true', help='include the SHA-256 of each closed page byte range')
    args = parser.parse_args()
    try:
        if args.file == '-':
            report = inspect(sys.stdin.buffer.read(), args.fingerprint)
        else:
            report = inspect_file(args.file, args.fingerprint)
    except OSError as err:
        print(f'folio-dsc: {err}', file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        print(f"Indexed {len(report['pages'])} physical pages · declared {report['declared_pages']} · {report['bytes']} bytes")
        print('PHYSICAL  ORDINAL  [START, END)     LABEL')
        for page in report['pages']:
            bounds = f"[{page['start']}, {page['end']})"
            print(f"{page['physical']:8}  {str(page['ordinal']):>7}  {bounds:16} {json.dumps(page['label'], ensure_ascii=True)}")
            if 'sha256' in page:
                print('          SHA-256', page['sha256'])
        for issue in report['diagnostics']:
            print(f"@{issue['offset']} {issue['code']}: {issue['message']}")
    return 2 if not report['complete'] else int(bool(report['diagnostics']))


if __name__ == '__main__':
    raise SystemExit(main())
