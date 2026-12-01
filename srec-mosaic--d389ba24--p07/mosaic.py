"""Validate, compare and assemble sparse Motorola S-record images offline."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

WIDTH = {0: 2, 1: 2, 2: 3, 3: 4, 5: 2, 6: 3, 7: 4, 8: 3, 9: 2}


def encode(kind, address, payload=b''):
    body = address.to_bytes(WIDTH[kind], 'big') + payload
    prefix = bytes([len(body) + 1]) + body
    return f'S{kind}' + (prefix + bytes([~sum(prefix) & 255])).hex().upper()


def parse_record(line):
    if not re.fullmatch(rb'S[012356789](?:[0-9A-Fa-f]{2})+', line):
        raise ValueError('invalid S-record syntax or reserved record type')
    kind = int(chr(line[1]))
    raw = bytes.fromhex(line[2:].decode('ascii'))
    width = WIDTH[kind]
    if raw[0] != len(raw) - 1 or raw[0] < width + 1:
        raise ValueError('byte count mismatch or incomplete address')
    if sum(raw) % 256 != 255:
        raise ValueError('checksum mismatch')
    address = int.from_bytes(raw[1:1 + width], 'big')
    payload = raw[1 + width:-1]
    if kind >= 5 and payload:
        raise ValueError('count/termination record has data')
    if kind in (1, 2, 3) and address + len(payload) > 1 << (width * 8):
        raise ValueError('data crosses record address limit')
    return kind, address, payload


def read_source(path, image):
    contents = path.read_bytes()
    entries = []
    line_count = 0
    counted = ended = header = False
    for number, line in enumerate(contents.splitlines(), 1):
        if not line:
            continue
        try:
            kind, address, payload = parse_record(line)
            if ended:
                raise ValueError('record after termination')
            if kind == 0:
                if header or line_count or counted or address != 0:
                    raise ValueError('misplaced/repeated S0 or nonzero header address')
                header = True
            elif kind in (1, 2, 3):
                if counted:
                    raise ValueError('data after count record')
                line_count += 1
                for offset, byte in enumerate(payload):
                    image[address + offset][byte].append((str(path), number))
            elif kind in (5, 6):
                if counted or address != line_count:
                    raise ValueError('repeated or incorrect count record')
                counted = True
            else:
                ended = True
                entries.append((address, str(path), number))
        except ValueError as exc:
            raise ValueError(f'{path}:{number}: {exc}') from exc
    if not line_count:
        raise ValueError(f'{path}: missing data records')
    return {'path': str(path), 'sha256': hashlib.sha256(contents).hexdigest(),
            'data_records': line_count, 'count_present': counted, 'termination_present': ended}, entries


def spans(addresses):
    groups = []
    for address in addresses:
        if groups and groups[-1][1] == address:
            groups[-1][1] += 1
        else:
            groups.append([address, address + 1])
    return groups


def inspect(paths):
    image = defaultdict(lambda: defaultdict(list))
    sources, starts = [], []
    for path in paths:
        info, entries = read_source(path, image)
        sources.append(info)
        starts.extend(entries)
    order = sorted(image)
    if not order:
        raise ValueError('no populated bytes across input files')
    conflicts, coverage = [], []
    identical = 0
    for address in order:
        values = image[address]
        if len(values) > 1:
            conflicts.append({'address': address, 'variants': [
                {'byte': byte, 'source_lines': origins} for byte, origins in sorted(values.items())]})
        elif len(next(iter(values.values()))) > 1:
            identical += 1
        origins = sorted(pair for lines in values.values() for pair in lines)
        if coverage and coverage[-1]['end'] == address and coverage[-1]['source_lines'] == origins:
            coverage[-1]['end'] += 1
        else:
            coverage.append({'start': address, 'end': address + 1, 'source_lines': origins})
    entry_values = sorted({entry for entry, _, _ in starts})
    report = {'schema': 1, 'inputs': sources, 'ranges': spans(order), 'populated_bytes': len(order),
              'identical_overlap_bytes': identical, 'conflicts': conflicts, 'coverage': coverage,
              'entry_claims': starts, 'entry_conflict': len(entry_values) > 1}
    return image, report, entry_values


def select_width(image, entry, width):
    highest = max(max(image), entry if entry is not None else 0)
    required = max(2, (highest.bit_length() + 7) // 8)
    width = required if width == 'auto' else int(width) // 8
    if width < required:
        raise ValueError(f'requested width cannot represent address 0x{highest:X}')
    return width


def address_signature(image, ranges, entry):
    """Versioned digest of populated ranges and entry, independent of record framing."""
    digest = hashlib.sha256(b'SREC-MOSAIC-MAP-v1\0')
    digest.update((entry if entry is not None else 1 << 32).to_bytes(8, 'big'))
    segments = []
    for start, end in ranges:
        segment = hashlib.sha256()
        for pos in range(start, end, 65536):
            segment.update(bytes(next(iter(image[a])) for a in range(pos, min(end, pos + 65536))))
        digest.update(start.to_bytes(4, 'big') + end.to_bytes(8, 'big') + segment.digest())
        segments.append({'start': start, 'end': end, 'sha256': segment.hexdigest()})
    return {'format': 'SREC-MOSAIC-MAP-v1', 'sha256': digest.hexdigest(), 'segments': segments}


def render(image, report, entry, width, chunk):
    lines = [encode(0, 0, b'MOSAIC')]
    for start, end in report['ranges']:
        for pos in range(start, end, chunk):
            data = bytes(next(iter(image[a])) for a in range(pos, min(end, pos + chunk)))
            lines.append(encode(width - 1, pos, data))
    count = len(lines) - 1
    if count <= 0xffffff:
        lines.append(encode(5 if count < 65536 else 6, count))
    if entry is not None:
        lines.append(encode(11 - width, entry))
    return ('\n'.join(lines) + '\n').encode('ascii')


def write(path, blob):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(blob)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=['audit', 'merge'])
    ap.add_argument('inputs', nargs='+', type=Path)
    ap.add_argument('-o', '--output', type=Path)
    ap.add_argument('--report', type=Path, help='write JSON report (otherwise stdout)')
    ap.add_argument('--width', choices=['auto', '16', '24', '32'], default='auto')
    ap.add_argument('--chunk', type=int, choices=range(1, 251), metavar='1..250', default=32)
    ap.add_argument('--entry', type=lambda s: int(s, 0), help='explicit entry address; resolves entry disagreement')
    args = ap.parse_args(argv)
    if bool(args.output) != (args.action == 'merge'):
        ap.error('merge requires -o; audit does not write an image')
    if args.entry is not None and not 0 <= args.entry <= 0xffffffff:
        ap.error('entry outside 32-bit address space')
    try:
        paths = args.inputs + [p for p in [args.output, args.report] if p]
        if len({p.resolve() for p in paths}) != len(paths):
            raise ValueError('repeated path or output aliases an input')
        image, report, entries = inspect(args.inputs)
        entry = args.entry if args.entry is not None else (entries[0] if len(entries) == 1 else None)
        blocked = bool(report['conflicts']) or (report['entry_conflict'] and args.entry is None)
        report.update(selected_entry=entry, entry_override=args.entry is not None, mergeable=not blocked)
        blob = None
        if not blocked:
            width = select_width(image, entry, args.width)
            report['output_address_bits'] = width * 8
            report['address_signature'] = address_signature(image, report['ranges'], entry)
        if args.output and not blocked:
            blob = render(image, report, entry, width, args.chunk)
            report['output_sha256'] = hashlib.sha256(blob).hexdigest()
        data = (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode()
        if args.report:
            write(args.report, data)
        else:
            sys.stdout.buffer.write(data)
        if blob is not None:
            write(args.output, blob)
        return 2 if blocked else 0
    except (ValueError, OSError) as exc:
        print(f'mosaic: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
