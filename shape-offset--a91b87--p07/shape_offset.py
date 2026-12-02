"""Audit or rebuild the positional index of a local Esri shapefile."""
import argparse
from contextlib import ExitStack
import errno
import json
import os
from pathlib import Path
import stat
import struct
import sys
import tempfile

from records import FormatError, entries, read_header


class OperationError(ValueError):
    pass


def open_regular(path):
    if not stat.S_ISREG(path.stat().st_mode):
        raise OperationError('regular_file_required')
    return path.open('rb')


class Comparison:
    """Bound output even when every incoming index entry is stale."""
    def __init__(self, stream):
        self.stream = stream
        self.header = stream.read(100) if stream else b''
        self.count = 0
        self.first = []

    def issue(self, code, offset, record=None, **fields):
        self.count += 1
        if len(self.first) < 20:
            self.first.append(dict(code=code, shx_byte=offset, record=record, **fields))

    def row(self, number, expected):
        if self.stream is None or len(self.header) != 100:
            return
        offset = 100 + 8 * (number - 1)
        raw = self.stream.read(8)
        if len(raw) != 8:
            if raw:
                self.issue('entry_incomplete', offset, number, bytes_read=len(raw))
            return
        actual = struct.unpack('>ii', raw)
        for i, field in enumerate(('offset_words', 'length_words')):
            if actual[i] != expected[i]:
                self.issue(field, offset + 4 * i, number, actual=actual[i], expected=expected[i])

    def finish(self, expected_header, count):
        if self.stream is None:
            return dict(status='missing', difference_count=0, first_differences=[])
        if len(self.header) != 100:
            self.issue('short_index_header', len(self.header))
        else:
            for offset, stop, field in [(0, 4, 'index_file_code'), (4, 24, 'index_reserved'),
                                        (24, 28, 'index_declared_size'), (28, 32, 'index_version'),
                                        (32, 36, 'index_shape_type'), (36, 100, 'index_extent')]:
                if expected_header[offset:stop] != self.header[offset:stop]:
                    self.issue(field, offset)
        expected_size = 100 + count * 8
        size = os.fstat(self.stream.fileno()).st_size
        available, remainder = divmod(max(0, size - 100), 8)
        partial = None
        if remainder and available < count:
            partial = dict(record=available + 1, shx_byte=100 + 8 * available, bytes_read=remainder)
        first_missing = available + 1 + int(bool(remainder))
        missing = None
        if first_missing <= count:
            missing = dict(first=first_missing, last=count, count=count - first_missing + 1,
                           shx_byte=100 + 8 * (first_missing - 1))
            self.issue('missing_record_range', missing['shx_byte'], first_missing,
                       last=count, count=missing['count'])
        if size != expected_size:
            self.issue('index_physical_size', min(size, expected_size), actual=size, expected=expected_size)
        return dict(status='different' if self.count else 'matching',
                    difference_count=self.count, first_differences=self.first,
                    partial_record=partial, missing_records=missing)


def companion(shp, explicit):
    if explicit is not None:
        return explicit
    candidates = [name for name in (shp.with_suffix('.shx'), shp.with_suffix('.SHX')) if name.exists()]
    if len(candidates) == 2 and not candidates[0].samefile(candidates[1]):
        raise OperationError('ambiguous_index_use_explicit_path')
    return candidates[0] if candidates else shp.with_suffix('.shx')


def revision(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def explain_offsets(source, size, kind, differences):
    """Map reported offsets to known record boundaries, never to guesses in payload bytes."""
    pending = []
    for difference in differences:
        if difference['code'] != 'offset_words':
            continue
        pos = difference['actual'] * 2
        if pos < 0:
            difference['lands_in'] = {'region': 'before_file'}
        elif pos < 100:
            difference['lands_in'] = {'region': 'file_header', 'byte_in_region': pos}
        elif pos >= size:
            difference['lands_in'] = {'region': 'end_of_file' if pos == size else 'past_eof'}
        else:
            pending.append((pos, difference))
    pending.sort(key=lambda row: row[0], reverse=True)
    if not pending:
        return
    for number, (start_words, length_words) in enumerate(entries(source, size, kind), 1):
        start = 2 * start_words
        end = start + 8 + 2 * length_words
        while pending and pending[-1][0] < end:
            pos, difference = pending.pop()
            if pos < start + 8:
                region, base = 'record_header', start
            else:
                region, base = 'record_contents', start + 8
            difference['lands_in'] = dict(region=region, record=number, byte_in_region=pos-base)
        if not pending:
            break


def operate(shp, index, output, explain=False):
    if shp.suffix.lower() != '.shp' or (output and output.suffix.lower() != '.shx'):
        raise OperationError('expected_shp_input_and_shx_output')
    index = companion(shp, index)
    if index.suffix.lower() != '.shx':
        raise OperationError('index_suffix')
    with ExitStack() as stack:
        source = stack.enter_context(open_regular(shp))
        unchanged = revision(os.fstat(source.fileno()))
        header, size, kind = read_header(source)
        try:
            index_stream = stack.enter_context(open_regular(index))
        except FileNotFoundError:
            index_stream = None
        comparison = Comparison(index_stream)
        staged = None
        if output is not None:
            if os.path.lexists(output):
                raise OperationError('output_exists')
            staged = stack.enter_context(tempfile.NamedTemporaryFile(prefix='.shx-', dir=output.parent))
            staged.write(header)
        count = 0
        for count, pair in enumerate(entries(source, size, kind), 1):
            comparison.row(count, pair)
            if staged:
                staged.write(struct.pack('>ii', *pair))
        expected_header = header[:24] + struct.pack('>i', 50 + 4 * count) + header[28:]
        report = comparison.finish(expected_header, count)
        if explain:
            explain_offsets(source, size, kind, report['first_differences'])
        if staged:
            staged.seek(0)
            staged.write(expected_header)
            staged.flush()
            os.fsync(staged.fileno())
        if revision(shp.stat()) != unchanged:
            raise OperationError('source_changed_during_scan')
        if staged:
            os.link(staged.name, output)
        return dict(action='rebuild' if staged else 'audit', shape_type=kind, shp_bytes=size,
                    records=count, shx_bytes=100 + 8 * count, inspected_index=report,
                    published=staged is not None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    for command in ('audit', 'rebuild'):
        sub = commands.add_parser(command)
        sub.add_argument('shp', type=Path)
        sub.add_argument('--index', type=Path, help='index to compare (default: matching basename)')
        if command == 'audit':
            sub.add_argument('--explain', action='store_true', help='identify which source record a stale offset addresses')
        if command == 'rebuild':
            sub.add_argument('--out', type=Path, required=True, help='fresh .shx destination')
    args = parser.parse_args(argv)
    try:
        result = operate(args.shp, args.index, getattr(args, 'out', None), getattr(args, 'explain', False))
        code = int(args.action == 'audit' and result['inspected_index']['status'] != 'matching')
    except FormatError as exc:
        result = dict(error=exc.code, shp_byte=exc.offset, record=exc.record, published=False)
        code = 2
    except OperationError as exc:
        result = dict(error=str(exc), published=False)
        code = 2
    except OSError as exc:
        result = dict(error=errno.errorcode.get(exc.errno, 'io_error'), published=False)
        code = 2
    print(json.dumps(result, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
