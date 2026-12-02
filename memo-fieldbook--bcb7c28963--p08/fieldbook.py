"""Export read-only dBASE III tables and their external memo references."""
import argparse
import codecs
from collections import Counter
from contextlib import ExitStack, contextmanager
from datetime import date
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import sys

from memo_bounds import BLOCK, extent, pointer


class FormatError(ValueError):
    pass


def line(out, obj):
    out.write(json.dumps(obj, ensure_ascii=True, allow_nan=False) + '\n')


def json_file(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def copy_source(src, dst):
    """Copy from an open regular file. Detect changes during the read."""
    sha = hashlib.sha256()
    with src.open('rb') as f, dst.open('xb') as out:
        before = os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise FormatError(f'expected regular file: {src}')
        while chunk := f.read(1024 * 1024):
            out.write(chunk)
            sha.update(chunk)
        after = os.fstat(f.fileno())
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise FormatError(f'source changed during copy: {src}')
    return {'name': src.name, 'member': dst.name, 'bytes': after.st_size, 'sha256': sha.hexdigest()}


@contextmanager
def mapped(path):
    with path.open('rb') as f:
        if os.fstat(f.fileno()).st_size:
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
                yield data
        else:
            yield b''


def schema(data):
    if len(data) < 32:
        raise FormatError('short DBF header')
    if data[0] not in (0x03, 0x83):
        raise FormatError(f'unsupported DBF version 0x{data[0]:02x}')
    count, head, stride = struct.unpack_from('<IHH', data, 4)
    if not 33 <= head <= len(data) or not stride:
        raise FormatError('unusable header/record size')
    if (head - 33) % 32 or data[head-1] != 0x0d:
        raise FormatError('expected aligned dBASE III field descriptors and terminator')
    fields = []
    offset = 1
    for pos in range(32, head-1, 32):
        name_raw = data[pos:pos+11].split(b'\0', 1)[0]
        name = name_raw.decode('ascii', 'backslashreplace')
        kind, width, decimals = chr(data[pos+11]), data[pos+16], data[pos+17]
        if not width or offset + width > stride:
            raise FormatError(f'field #{len(fields)+1} crosses record boundary or has zero width')
        fields.append({'ordinal': len(fields)+1, 'name': name, 'name_hex': name_raw.hex(),
                       'type': kind, 'width': width, 'decimals': decimals, 'offset': offset})
        offset += width
    if not fields or offset != stride:
        raise FormatError('field widths disagree with record size')
    memo_fields = [f for f in fields if f['type'] == 'M']
    if any(f['width'] != 10 for f in memo_fields) or (data[0] == 3 and memo_fields):
        raise FormatError('memo descriptor conflicts with dBASE III layout')
    return {'version': hex(data[0]), 'declared_rows': count, 'header_bytes': head,
            'record_bytes': stride, 'date_bytes_hex': data[1:4].hex(),
            'language_driver_byte': data[29], 'fields': fields}


def find_dbt(dbf, requested):
    if requested:
        if not requested.is_file():
            raise FormatError(f'explicit memo path does not exist: {requested}')
        return requested, 'explicit', []
    expected = dbf.with_suffix('.dbt').name.casefold()
    matches = sorted(p for p in dbf.parent.iterdir() if p.name.casefold() == expected and p.is_file())
    if len(matches) == 1:
        return matches[0], 'same_stem', []
    return None, ('ambiguous_sidecar' if matches else 'missing_sidecar'), [p.name for p in matches]


def decode(raw, encoding):
    try:
        return {'status': 'decoded', 'text': raw.decode(encoding or 'ascii')}
    except UnicodeDecodeError as err:
        return {'status': 'decode_error' if encoding else 'encoding_required',
                'first_invalid_relative_byte': err.start}


def field_value(raw, kind, encoding):
    if kind == 'M':
        status, block = pointer(raw)
        return {'status': status, 'block': block}
    if kind == 'C':
        return decode(raw.rstrip(b' '), encoding)
    if kind not in ('D', 'L', 'N'):
        return {'status': 'unsupported_type'}
    value = raw.strip(b' ')
    if kind == 'D' and raw == b'00000000':
        return {'status': 'blank'}
    if not value or (kind == 'L' and value == b'?'):
        return {'status': 'blank'}
    if kind == 'L' and value.upper() in (b'Y', b'T', b'N', b'F'):
        return {'status': 'valid', 'value': value.upper() in (b'Y', b'T')}
    if kind == 'N' and re.fullmatch(rb'-?(?:\d+(?:\.\d*)?|\.\d+)', value):
        return {'status': 'valid', 'decimal_text': value.decode('ascii')}
    if kind == 'D' and len(value) == 8 and value.isdigit():
        try:
            day = date(int(value[:4]), int(value[4:6]), int(value[6:]))
            return {'status': 'valid', 'value': day.isoformat()}
        except ValueError:
            pass
    return {'status': 'invalid_value'}


def write_records(data, info, encoding, out, issues):
    refs = Counter()
    row_counts = Counter()
    head, stride = info['header_bytes'], info['record_bytes']
    pos = head
    for number in range(1, info['declared_rows'] + 1):
        if pos + stride > len(data) or data[pos] == 0x1a:
            issues('incomplete_row_set', at=pos, first_missing_row=number,
                   remaining_declared=info['declared_rows'] - number + 1)
            break
        flag = data[pos]
        state = {0x20: 'active', 0x2a: 'deleted'}.get(flag, 'unknown')
        row_counts[state] += 1
        if state == 'unknown':
            issues('unknown_row_flag', row=number, at=pos, raw=flag)
        values = []
        for f in info['fields']:
            start = pos + f['offset']
            raw = data[start:start + f['width']]
            item = field_value(raw, f['type'], encoding)
            status = item['status']
            if status == 'reference':
                refs[item['block']] += 1
            elif status not in ('valid', 'blank', 'decoded'):
                issues(status, row=number, field=f['ordinal'], at=start)
            values.append(item)
        line(out, {'row': number, 'offset': pos, 'state': state,
                   'flag_hex': f'{flag:02x}', 'fields': values})
        pos += stride
    remaining = len(data) - pos
    if remaining and not (remaining == 1 and data[pos] == 0x1a):
        issues('unclassified_dbf_tail', at=pos, bytes=remaining)
    return refs, dict(row_counts)


def write_memos(data, refs, encoding, limit, out, issues, sidecar):
    counts = Counter()
    ends_with_memo = False
    blocks = sorted(refs)
    for index, block in enumerate(blocks):
        if data is None:
            item = {'status': sidecar, 'start': block * BLOCK}
        else:
            next_block = blocks[index+1] if index+1 < len(blocks) else None
            item = extent(data, block, next_block, limit)
        status = item['status']
        counts[status] += 1
        if status == 'terminated':
            if item['terminator_end'] == len(data):
                ends_with_memo = True
            raw = data[item['start']:item['end']]
            item['sha256'] = hashlib.sha256(raw).hexdigest()
            item['reading'] = decode(raw, encoding)
            if item['reading']['status'] != 'decoded':
                issues(item['reading']['status'], block=block, at=item['start'])
        else:
            issues(status, block=block, **{k: v for k, v in item.items() if k != 'status'})
        line(out, {'block': block, 'reference_count': refs[block], **item})
    return dict(counts), ends_with_memo


def dbt_layout(memo, ends_with_memo, issue):
    if memo is None:
        return None
    size = len(memo)
    remainder = size % BLOCK
    if size < BLOCK:
        tail = 'short_header'
        issue('short_dbt_header', bytes=size)
    elif not remainder:
        tail = 'block_aligned'
    elif ends_with_memo:
        # Some DB3 writers flush the terminator without padding the last block.
        tail = 'ends_at_memo_terminator'
    else:
        tail = 'unclassified_partial_block'
        issue('partial_dbt_block', bytes=remainder)
    return {'block_bytes': BLOCK, 'terminator_hex': '1a1a', 'bytes': size,
            'trailing_bytes_after_whole_blocks': remainder, 'tail': tail}


def export(dbf, outdir, dbt, encoding, limit):
    if encoding:
        encoding = codecs.lookup(encoding).name
        # Accept ASCII-compatible character encodings as used by C and DBT fields.
        if b'ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123'.decode(encoding) != 'ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123':
            raise FormatError('expected ASCII-compatible text encoding')
    if not dbf.is_file():
        raise FormatError(f'DBF source is not a regular file: {dbf}')
    outdir.mkdir(mode=0o700)
    try:
        sources = [copy_source(dbf, outdir / 'source.dbf')]
        with ExitStack() as stack:
            data = stack.enter_context(mapped(outdir/'source.dbf'))
            info = schema(data)
            memo = None
            sidecar = 'not_applicable'
            choices = []
            if info['version'] == '0x83' or dbt:
                path, sidecar, choices = find_dbt(dbf, dbt)
                if path is not None:
                    if path.samefile(dbf):
                        raise FormatError('DBF and DBT refer to the same source')
                    sources.append(copy_source(path, outdir/'source.dbt'))
                    memo = stack.enter_context(mapped(outdir/'source.dbt'))
            counts = Counter()
            issue_file, row_file, memo_file = [
                stack.enter_context((outdir/name).open('x', encoding='utf-8'))
                for name in ('issues.jsonl', 'rows.jsonl', 'memos.jsonl')]

            def issue(code, **details):
                counts[code] += 1
                line(issue_file, {'code': code, **details})

            if sidecar in ('ambiguous_sidecar', 'missing_sidecar'):
                issue(sidecar, candidates=choices)
            refs, row_counts = write_records(data, info, encoding, row_file, issue)
            memo_counts, ends_with_memo = write_memos(memo, refs, encoding, limit, memo_file, issue, sidecar)
            layout = dbt_layout(memo, ends_with_memo, issue)
        summary = {'rows': row_counts, 'memo_blocks': memo_counts, 'issues': dict(counts)}
        generated = {name: digest(outdir/name) for name in ('issues.jsonl', 'rows.jsonl', 'memos.jsonl')}
        json_file(outdir/'manifest.json', {'format': 'memo-fieldbook/1', 'sources': sources,
                  'table': info, 'sidecar_selection': sidecar, 'encoding': encoding,
                  'memo_payload_limit': limit, 'dbt_layout': layout,
                  'summary': summary, 'generated_sha256': generated})
        return summary
    except BaseException:
        shutil.rmtree(outdir)
        raise


def verify(outdir):
    manifest_path = outdir/'manifest.json'
    if manifest_path.is_symlink():
        raise FormatError('manifest must be a regular file in the export')
    m = json.loads(manifest_path.read_text(encoding='utf-8'))
    if m['format'] != 'memo-fieldbook/1':
        raise FormatError('unsupported manifest version')
    source_names = [s['member'] for s in m['sources']]
    derived = {'issues.jsonl', 'rows.jsonl', 'memos.jsonl'}
    if source_names not in (['source.dbf'], ['source.dbf', 'source.dbt']) or set(m['generated_sha256']) != derived:
        raise FormatError('incomplete or unexpected manifest member list')
    entries = {s['member']: s['sha256'] for s in m['sources']}
    entries.update(m['generated_sha256'])
    for name, expected in entries.items():
        path = outdir/name
        if not path.is_file() or path.is_symlink() or digest(path) != expected:
            raise FormatError(f'checksum or file type mismatch: {name}')
    for src in m['sources']:
        if (outdir/src['member']).stat().st_size != src['bytes']:
            raise FormatError(f"source size mismatch: {src['member']}")
    return {'verified_sha256_members': len(entries)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest='action', required=True)
    sub = cmds.add_parser('export', help='write a new preservation directory')
    sub.add_argument('dbf', type=Path)
    sub.add_argument('new_directory', type=Path)
    sub.add_argument('--dbt', type=Path, help='choose a specific memo file')
    sub.add_argument('--encoding', help='explicit ASCII-compatible text encoding; default reads ASCII only')
    sub.add_argument('--memo-limit', type=int, default=1024*1024, metavar='BYTES',
                     help='maximum payload size for text interpretation (1..16777216)')
    v = cmds.add_parser('verify', help='recheck source snapshots and derived streams against manifest hashes')
    v.add_argument('directory', type=Path)
    args = p.parse_args()
    try:
        if args.action == 'verify':
            result = verify(args.directory)
        else:
            if not 1 <= args.memo_limit <= 16*1024*1024:
                p.error('--memo-limit must be 1..16777216')
            result = export(args.dbf, args.new_directory, args.dbt, args.encoding, args.memo_limit)
        print(json.dumps(result, ensure_ascii=True))
    except (OSError, ValueError, LookupError, TypeError, UnicodeError) as err:
        p.exit(2, f'fieldbook: {err}\n')


if __name__ == '__main__':
    main()
