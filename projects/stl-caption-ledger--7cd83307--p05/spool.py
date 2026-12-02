#!/usr/bin/env python3
"""Inspect EBU STL cue timing, characters, and their physical byte ranges."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from stl_text import TABLES, extract

VERSION = '3.0.0'
RATES = {'STL25.01': 25, 'STL30.01': 30}
DISPLAYS = {' ': 'undefined', '0': 'open', '1': 'level-1 teletext', '2': 'level-2 teletext'}


def field(data, start, size):
    return data[start:start + size].decode('ascii', 'backslashreplace')


def timecode(raw, offset, fps, usable, report):
    label = ':'.join(f'{part:02d}' for part in raw)
    valid = fps is not None and usable
    for n, (part, limit) in enumerate(zip(raw, (24, 60, 60, fps))):
        if limit and part >= limit and usable:
            report('invalid_timecode', offset + n, f'Timecode {label} exceeds its field range.')
            valid = False
    frames = None
    if valid:
        h, m, s, f = raw
        frames = ((h * 60 + m) * 60 + s) * fps + f
    return {'label': label, 'frame': frames, 'offset': offset}


def inspect(data, trace=None):
    result = {'schema': 'subtitle-spool/1', 'sha256': hashlib.sha256(data).hexdigest(),
              'size': len(data), 'header': None, 'blocks': [], 'cues': [], 'diagnostics': []}

    def report(code, offset, message):
        result['diagnostics'].append({'code': code, 'offset': offset, 'message': message})

    if len(data) < 1024:
        report('short_header', len(data), f'GSI requires 1024 bytes, found {len(data)}.')
        return result
    if data[3:6] != b'STL':
        report('unrecognized', 3, 'Expected an EBU STL disk-format code at bytes 3–10.')
        return result
    cpn, dfc = field(data, 0, 3), field(data, 3, 8)
    dsc, cct, tcs = field(data, 11, 1), field(data, 12, 2), field(data, 255, 1)
    fps = RATES.get(dfc)
    if fps is None:
        report('unknown_rate', 3, f'Unsupported disk format {dfc!r}. Raw clock labels retained.')
    if cct not in TABLES:
        report('unknown_table', 12, f'Unsupported character table {cct!r}. Text withheld.')
    if dsc not in DISPLAYS:
        report('unknown_display', 11, f'Unrecognized display standard {dsc!r}.')
    if tcs not in ('0', '1'):
        report('unknown_time_status', 255, f'Unknown timecode status {tcs!r}.')
    title = None
    if cpn in ('437', '850', '860', '863', '865'):
        title = data[16:48].rstrip(b' ').decode('cp' + cpn)
    else:
        report('unknown_header_page', 0, f'Unknown GSI code page {cpn!r}. Title withheld.')
    header = {'disk_format': dfc, 'fps': fps, 'display_code': dsc, 'display': DISPLAYS.get(dsc),
              'character_table': cct, 'alphabet': TABLES.get(cct), 'code_page': cpn, 'title': title,
              'language': field(data, 14, 2), 'timecode_status': tcs,
              'programme_start_raw': field(data, 256, 8), 'first_cue_raw': field(data, 264, 8)}
    result['header'] = header
    blocks, tail = divmod(len(data) - 1024, 128)
    if tail:
        report('short_block', 1024 + blocks * 128, f'Trailing TTI has {tail} of 128 bytes.')
    pending = []
    seen = set()

    def close_chain(chain):
        first = chain[0]
        key = (first['group'], first['number'])
        start = first['offset']
        raw = data[start:start + 16]
        number = first['number']
        if number in seen:
            report('duplicate_cue', start + 1, f'Subtitle number {number} already occurred on this disk.')
        elif result['cues'] and number != result['cues'][-1]['number'] + 1:
            previous = result['cues'][-1]['number']
            report('number_sequence', start + 1, f'Subtitle {number} follows {previous}; expected {previous + 1}.')
        seen.add(number)
        stream = []
        for order, item in enumerate(chain):
            offset, ebn = item['offset'], item['extension']
            if ebn != 255 and ebn != order:
                report('extension_order', offset + 3, f'Expected extension {order:02x}, found {ebn:02x}.')
            begin, end = item['text_range']
            stream.extend((data[n], n) for n in range(begin, end))
        complete = chain[-1]['extension'] == 255
        if not complete:
            report('missing_final', chain[-1]['offset'] + 3, 'Subtitle chain has no FF final block.')
        text, controls, accents = extract(stream, cct, dsc, report, trace)
        tin = timecode(raw[5:9], start + 5, fps, tcs == '1', report)
        tout = timecode(raw[9:13], start + 9, fps, tcs == '1', report)
        if tin['frame'] is not None and tout['frame'] is not None and tout['frame'] < tin['frame']:
            report('time_reversal', start + 9, 'Out precedes in. Check midnight rollover or bad clock.')
        if raw[15] > 1:
            report('bad_comment_flag', start + 15, 'Unrecognized comment flag.')
        result['cues'].append({'group': key[0], 'number': key[1],
            'kind': {0: 'subtitle', 1: 'comment'}.get(raw[15], 'unknown'),
            'final_block_seen': complete, 'time_in': tin, 'time_out': tout, 'text': text,
            'block_offsets': [item['offset'] for item in chain], 'row': raw[13],
            'justification': raw[14], 'cumulative_status': raw[4],
            'controls': controls, 'accents': accents})

    for i in range(blocks):
        offset = 1024 + 128 * i
        raw = data[offset:offset + 128]
        number, ebn = int.from_bytes(raw[1:3], 'little'), raw[3]
        item = {'offset': offset, 'group': raw[0], 'number': number, 'extension': ebn}
        result['blocks'].append(item)
        if ebn == 254 or 240 <= ebn <= 253:
            item['role'] = 'private' if ebn == 254 else 'reserved'
            item['payload_range'] = [offset + 16, offset + 128]
            if ebn != 254:
                report('reserved_extension', offset + 3, f'Excluded reserved extension {ebn:02x}.')
            continue
        item['role'] = 'final' if ebn == 255 else 'continuation'
        stop = raw.find(b'\x8f', 16)
        if stop < 0:
            stop = 128
            if ebn == 255:
                report('missing_terminator', offset + 127, 'Final text field lacks 8F padding.')
        else:
            for pos in range(stop + 1, 128):
                if raw[pos] != 0x8f:
                    report('data_after_padding', offset + pos, 'Non-padding data follows first 8F.')
                    break
        item['text_range'] = [offset + 16, offset + stop]
        if pending and (item['number'], item['group']) != (pending[0]['number'], pending[0]['group']):
            close_chain(pending)
            pending = []
        pending.append(item)
        if ebn == 255:
            close_chain(pending)
            pending = []
    if pending:
        close_chain(pending)

    for name, pos, count in [('declared_blocks', 238, blocks), ('declared_subtitles', 243, len(result['cues']))]:
        value = data[pos:pos + 5]
        header[name + '_raw'] = field(data, pos, 5)
        digits = value.strip(b' ')
        header[name] = int(digits) if digits.isdigit() else None
        if header[name] is None:
            report('invalid_count', pos, f'{name} contains invalid digits: {value!r}.')
        elif header[name] != count:
            report('count_mismatch', pos, f'{name} is {value!r}; observed {count}.')
    return result


def readable(result):
    h = result['header']
    lines = []
    if h:
        lines.extend([h['title'] or '(untitled)', f"{h['disk_format']} | {h['display']} | CCT {h['character_table']} {h['alphabet'] or ''}",
                      f"{len(result['blocks'])} TTI · {len(result['cues'])} cue records"])
        if h['timecode_status'] != '1':
            lines.append('Raw clock values only (GSI timecode status is not 1).')
    for c in result['cues']:
        label = f"{c['group']}/{c['number']}  {c['kind']}"
        clock = f"{c['time_in']['label']} → {c['time_out']['label']}"
        offsets = ', '.join(f'0x{x:04x}' for x in c['block_offsets'])
        lines.extend(['', f'{label}  {clock}  [{offsets}]',
                      c['text'] if c['text'] is not None else '[unsupported character table]'])
    if result['diagnostics']:
        lines.append('\nDiagnostics')
        for d in result['diagnostics']:
            lines.append(f"0x{d['offset']:04x}  {d['code']}  {d['message']}")
    return '\n'.join(lines).strip('\n')



# Inclusive start positions in the GSI and TTI field directories of Tech 3264.
GSI = [(0, 'CPN'), (3, 'DFC'), (11, 'DSC'), (12, 'CCT'), (14, 'LC'), (16, 'OPT'),
       (48, 'OET'), (80, 'TPT'), (112, 'TET'), (144, 'TN'), (176, 'TCD'), (208, 'SLR'),
       (224, 'CD'), (230, 'RD'), (236, 'RN'), (238, 'TNB'), (243, 'TNS'), (248, 'TNG'),
       (251, 'MNC'), (253, 'MNR'), (255, 'TCS'), (256, 'TCP'), (264, 'TCF'), (272, 'TND'),
       (273, 'DSN'), (274, 'CO'), (277, 'PUB'), (309, 'EN'), (341, 'ECD'), (373, 'spare'),
       (448, 'UDA')]
TTI = [(0, 'SGN'), (1, 'SN'), (3, 'EBN'), (4, 'CS'), (5, 'TCI'), (9, 'TCO'),
       (13, 'VP'), (14, 'JC'), (15, 'CF'), (16, 'TF')]


def locate(result, data, trace):
    offset = trace['offset']
    trace.update(byte_hex=f'{data[offset]:02x}')
    if offset < 1024:
        section, start, fields = 'GSI', 0, GSI
    else:
        block_index = (offset - 1024) // 128
        if block_index >= len(result['blocks']):
            trace['section'] = 'undecoded'
            return
        block = result['blocks'][block_index]
        section, start, fields = 'TTI', block['offset'], TTI
        trace.update(group=block['group'], number=block['number'], block_role=block['role'])
    pos, name = next(pair for pair in reversed(fields) if pair[0] <= offset - start)
    trace.update(section=section, field=name, field_start=start + pos)
    if name == 'TF' and 'text_range' in block and offset >= block['text_range'][1]:
        trace['unused'] = 'padding' if data[offset] == 0x8f else 'after-padding'


def address(value):
    try:
        return int(value, 16 if value.lower().startswith('0x') else 10)
    except ValueError:
        raise argparse.ArgumentTypeError('use a decimal or 0x-prefixed byte offset') from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', help='EBU Tech 3264 binary file, or - for stdin')
    parser.add_argument('--format', choices=['json', 'text'], default='text')
    parser.add_argument('--at', type=address, metavar='BYTE', help='trace one absolute source byte (decimal or hex); outputs JSON')
    parser.add_argument('--version', action='version', version=VERSION)
    args = parser.parse_args()
    try:
        data = sys.stdin.buffer.read() if args.file == '-' else Path(args.file).read_bytes()
    except OSError as exc:
        parser.exit(1, f'spool: {exc}\n')
    trace = None
    if args.at is not None:
        if not 0 <= args.at < len(data):
            parser.exit(2, f'spool: byte offset outside input of {len(data)} bytes\n')
        trace = {'offset': args.at}
    result = inspect(data, trace)
    if trace is not None:
        locate(result, data, trace)
        print(json.dumps({'sha256': result['sha256'], 'byte': trace,
                          'diagnostics': result['diagnostics']}, indent=2, ensure_ascii=False))
        return 2 if result['diagnostics'] else 0
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.format == 'json' else readable(result))
    return 2 if result['diagnostics'] else 0


if __name__ == '__main__':
    sys.exit(main())
