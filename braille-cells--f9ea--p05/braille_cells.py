"""Check and convert canonical North American six-dot Braille ASCII."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

ASCII_BY_MASK = " A1B'K2L@CIF/MSP\"E3H9O6R^DJG>NTQ,*5<-U8V.%[$+X!&;:4\\0Z7(_?W]#Y)="
TO_UNICODE = {ord(char): 0x2800 + mask for mask, char in enumerate(ASCII_BY_MASK)}
TO_BRF = {value: key for key, value in TO_UNICODE.items()}
INVALID = {'brf': re.compile(r'[^\x20-\x5f]'), 'unicode': re.compile(r'[^\u2800-\u283f]')}
LINE_BREAK = re.compile(r'\r\n|[\r\n]')


def read_input(path, form):
    data = sys.stdin.buffer.read() if path == '-' else Path(path).read_bytes()
    # Keep each malformed input byte visible in a located diagnostic.
    return data.decode('latin1') if form == 'brf' else data.decode('utf-8', errors='surrogateescape')


def pages(text):
    if not text:
        return
    parts = text.split('\f')
    if text.endswith('\f'):
        parts.pop()
    for part in parts:
        lines = LINE_BREAK.split(part) if part else []
        if part.endswith(('\n', '\r')):
            lines.pop()
        yield lines


def describe(value, form):
    number = ord(value)
    if form == 'brf':
        return f'byte 0x{number:02X}'
    if 0xDC80 <= number <= 0xDCFF:
        return f'byte 0x{number - 0xDC00:02X}'
    return f'U+{number:04X}'


def invalid_cells(line, form, page, row):
    for match in INVALID[form].finditer(line):
        yield {'kind': 'invalid', 'page': page, 'line': row, 'cell': match.start() + 1,
               'value': describe(match.group(), form)}


def preflight(text, form, width, height):
    issues = []
    page_count = max_width = max_height = cells = 0
    for page_count, lines in enumerate(pages(text), 1):
        max_height = max(max_height, len(lines))
        for row, line in enumerate(lines, 1):
            cells += len(line)
            max_width = max(max_width, len(line))
            if row == height + 1:
                issues.append({'kind': 'height', 'page': page_count, 'line': row, 'cell': 1,
                               'observed': len(lines), 'limit': height})
            if len(line) > width:
                issues.append({'kind': 'width', 'page': page_count, 'line': row, 'cell': width + 1,
                               'observed': len(line), 'limit': width})
            issues.extend(invalid_cells(line, form, page_count, row))
    return {'format': form, 'pages': page_count, 'form_feeds': text.count('\f'),
            'ends_with_form_feed': text.endswith('\f'), 'max_width': max_width,
            'max_height': max_height, 'cell_positions': cells, 'width_limit': width,
            'height_limit': height, 'ok': not issues, 'issues': issues}


def diagnostic(issue):
    place = 'page {page}, line {line}, cell {cell}'.format(**issue)
    if issue['kind'] == 'invalid':
        return f"{place}: unsupported {issue['value']}"
    return f"{place}: {issue['kind']} {issue['observed']} exceeds limit {issue['limit']}"


def write_output(path, data):
    if path == '-':
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
        return
    destination = Path(path).resolve()
    mode = stat.S_IMODE(destination.stat().st_mode) if destination.exists() else None
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
            temp = Path(stream.name)
            stream.write(data)
            if mode is not None:
                os.fchmod(stream.fileno(), mode)
        os.replace(temp, destination)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def convert(text, form, path):
    for page, lines in enumerate(pages(text), 1):
        for row, line in enumerate(lines, 1):
            error = next(invalid_cells(line, form, page, row), None)
            if error:
                print(diagnostic(error), file=sys.stderr)
                return 1
    if form == 'brf':
        data = text.translate(TO_UNICODE).encode('utf-8')
    else:
        data = text.translate(TO_BRF).encode('ascii')
    write_output(path, data)
    return 0


def positive(value):
    result = int(value)
    if result < 1:
        raise argparse.ArgumentTypeError('expected a positive integer')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    check = commands.add_parser('check', help='measure physical pages and locate layout or cell errors')
    check.add_argument('--from', dest='form', choices=INVALID, default='brf')
    check.add_argument('--width', type=positive, default=40, help='maximum cells per row (default 40)')
    check.add_argument('--height', type=positive, default=25, help='maximum rows per page (default 25)')
    check.add_argument('--json', action='store_true', help='write a machine-readable report')
    check.add_argument('input', nargs='?', default='-', help='source file, or - for stdin')
    for command, form, help_text in [('decode', 'brf', 'convert BRF to UTF-8 Unicode cells'),
                                     ('encode', 'unicode', 'convert UTF-8 Unicode cells to BRF')]:
        tool = commands.add_parser(command, help=help_text)
        tool.set_defaults(form=form)
        tool.add_argument('input', nargs='?', default='-', help='source file, or - for stdin')
        tool.add_argument('-o', '--output', default='-', help='destination file, or - for stdout')
    args = parser.parse_args()
    try:
        text = read_input(args.input, args.form)
        if args.command != 'check':
            if args.input != '-' and args.output != '-' and Path(args.output).exists():
                if os.path.samefile(args.input, args.output):
                    parser.error('use a different output file to preserve the original')
            return convert(text, args.form, args.output)
        report = preflight(text, args.form, args.width, args.height)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print('{pages} page(s), {form_feeds} form feed(s), longest row {max_width} cells, '
                  'tallest page {max_height} rows'.format(**report))
            for issue in report['issues']:
                print(diagnostic(issue))
            print('PASS' if report['ok'] else 'FAIL')
        return 0 if report['ok'] else 1
    except OSError as error:
        print(f'braille-cells: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
