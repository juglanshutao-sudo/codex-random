#!/usr/bin/env python3
"""Stable external sort of UTF-8 JSON Lines by one typed top-level field."""
import argparse
from contextlib import ExitStack
from dataclasses import asdict, dataclass
import errno
import heapq
import json
import os
from pathlib import Path
import sys
import tempfile


@dataclass
class Metrics:
    records: int = 0
    input_bytes: int = 0
    output_bytes: int = 0
    initial_runs: int = 0
    merge_passes: int = 0
    peak_run_bytes: int = 0
    peak_run_records: int = 0
    largest_record_bytes: int = 0
    peak_merge_head_bytes: int = 0
    requested_fan_in: int = 0
    effective_fan_in: int = 0
    peak_merge_inputs: int = 0
    temp_written_bytes: int = 0
    temp_read_bytes: int = 0
    peak_temp_bytes: int = 0


class Scratch:
    def __init__(self, folder, limit, stats):
        self.folder = folder
        self.limit = limit
        self.live = 0
        self.head_bytes = 0
        self.stats = stats

    def path(self, level, number):
        return self.folder / f'{level}-{number}.jsonl'

    def write(self, stream, rows):
        for raw in rows:
            new_size = self.live + len(raw)
            if self.limit is not None and new_size > self.limit:
                raise ValueError(f'temp byte limit {self.limit} exceeded')
            stream.write(raw)
            self.live = new_size
            self.stats.temp_written_bytes += len(raw)
            self.stats.peak_temp_bytes = max(self.stats.peak_temp_bytes, self.live)

    def read(self, source):
        for row in source:
            size = len(row)
            self.stats.temp_read_bytes += size
            self.head_bytes += size
            self.stats.peak_merge_head_bytes = max(self.stats.peak_merge_head_bytes, self.head_bytes)
            try:
                yield row
            finally:
                self.head_bytes -= size

    def discard(self, path):
        size = path.stat().st_size
        path.unlink()
        self.live -= size


def unique_fields(pairs):
    obj = {}
    for name, value in pairs:
        if name in obj:
            raise ValueError('duplicate object field')
        obj[name] = value
    return obj


def reject_constant(token):
    raise ValueError(f'illegal JSON number {token}')


def key_for(raw, options):
    # Fractional tokens are valid in payload fields and invalid for both key types.
    obj = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_fields,
                     parse_constant=reject_constant, parse_float=lambda _: None)
    if type(obj) is not dict or options.key not in obj:
        raise ValueError(f'expected an object with field {options.key!r}')
    key = obj[options.key]
    expected = int if options.type == 'integer' else str
    if type(key) is not expected:
        raise ValueError(f'field {options.key!r} must have type {options.type}')
    return key


def spill(rows, scratch, stats):
    rows.sort(key=lambda item: item[0])
    with scratch.path(0, stats.initial_runs).open('xb') as stream:
        scratch.write(stream, (raw for _, raw in rows))
    stats.initial_runs += 1
    rows.clear()


def split_runs(options, scratch, stats):
    rows = []
    size = 0
    with options.input.open('rb') as source:
        while raw := source.readline(options.max_record_bytes + 1):
            stats.records += 1
            stats.input_bytes += len(raw)
            if not raw.endswith(b'\n'):
                raw += b'\n'
            if len(raw) > options.max_record_bytes:
                raise ValueError(f'line {stats.records}: exceeds max-record-bytes including LF')
            if rows and (size + len(raw) > options.run_bytes or len(rows) >= options.run_records):
                spill(rows, scratch, stats)
                size = 0
            try:
                key = key_for(raw, options)
            except (ValueError, RecursionError) as exc:
                raise ValueError(f'line {stats.records}: {exc}') from exc
            stats.largest_record_bytes = max(stats.largest_record_bytes, len(raw))
            rows.append((key, raw))
            size += len(raw)
            stats.peak_run_bytes = max(stats.peak_run_bytes, size)
            stats.peak_run_records = max(stats.peak_run_records, len(rows))
        if rows:
            spill(rows, scratch, stats)


def merge_group(paths, sink, scratch, options, final=False):
    stats = scratch.stats
    stats.peak_merge_inputs = max(stats.peak_merge_inputs, len(paths))
    # Each run represents a contiguous input interval. heapq.merge breaks equal
    # keys by iterator order, preserving the induction invariant across levels.
    with ExitStack() as stack:
        inputs = [scratch.read(stack.enter_context(path.open('rb'))) for path in paths]
        merged = heapq.merge(*inputs, key=lambda raw: key_for(raw, options))
        if final:
            for raw in merged:
                sink.write(raw)
                stats.output_bytes += len(raw)
        else:
            scratch.write(sink, merged)
    for path in paths:
        scratch.discard(path)


def descriptor_capacity(wanted):
    """Measure spare descriptors with one output descriptor already reserved."""
    if not wanted:
        return 0
    handles = []
    try:
        with open(os.devnull, 'rb') as sink:
            for _ in range(wanted):
                handles.append(os.dup(sink.fileno()))
    except OSError as exc:
        if exc.errno not in (errno.EMFILE, errno.ENFILE):
            raise
    finally:
        for fd in handles:
            os.close(fd)
    return len(handles)


def prepare_merge(options, scratch):
    stats = scratch.stats
    split_runs(options, scratch, stats)
    count = stats.initial_runs
    stats.requested_fan_in = options.fan_in
    wanted = min(count, options.fan_in)
    if count and options.merge_bytes is not None:
        needed = min(2, count) * stats.largest_record_bytes
        if options.merge_bytes < needed:
            raise ValueError(f'merge-bytes requires at least {needed} for the observed largest '
                             f'record ({stats.largest_record_bytes} bytes) and {min(2, count)} input(s)')
        wanted = min(wanted, options.merge_bytes // stats.largest_record_bytes)
    fan_in = descriptor_capacity(wanted)
    if fan_in < min(2, count):
        raise ValueError(f'only {fan_in} input descriptors free with the output open; '
                         'two input runs are needed for merging, one for a single run')
    stats.effective_fan_in = fan_in
    level = 0
    while count > fan_in:
        next_count = 0
        for start in range(0, count, fan_in):
            paths = [scratch.path(level, i) for i in range(start, min(start + fan_in, count))]
            dest = scratch.path(level + 1, next_count)
            if len(paths) == 1:
                paths[0].rename(dest)
            else:
                with dest.open('xb') as sink:
                    merge_group(paths, sink, scratch, options)
            next_count += 1
        level += 1
        stats.merge_passes += 1
        count = next_count
    return [scratch.path(level, i) for i in range(count)]


def execute(options):
    if options.output.is_symlink() or (options.output.exists() and not options.output.is_file()):
        raise ValueError('output must be absent or an ordinary file')
    # A source and spill writer must coexist. Directory cleanup also needs
    # descriptors on POSIX, so detect starvation before creating scratch.
    if descriptor_capacity(1) < 1:
        raise ValueError('need at least two spare file descriptors to read input and write runs')
    tmpname = None
    stats = Metrics()
    try:
        with tempfile.TemporaryDirectory(dir=options.temp_dir, prefix='quill-runs-') as tmp:
            scratch = Scratch(Path(tmp), options.temp_bytes, stats)
            paths = prepare_merge(options, scratch)
            with tempfile.NamedTemporaryFile(dir=options.output.parent, prefix='.quill-result-',
                                             delete=False) as staged:
                tmpname = staged.name
                merge_group(paths, staged, scratch, options, final=True)
                stats.merge_passes += int(len(paths) > 1)
                staged.flush()
                os.fsync(staged.fileno())
        os.replace(tmpname, options.output)
        tmpname = None
        return stats
    finally:
        if tmpname is not None:
            Path(tmpname).unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument('input', type=Path, help='UTF-8 JSONL source')
    p.add_argument('output', type=Path, help='destination file, atomically replaced')
    p.add_argument('--key', required=True, help='literal top-level field name')
    p.add_argument('--type', required=True, choices=['integer', 'string'], help='ascending key type')
    p.add_argument('--run-bytes', type=int, default=8*1024*1024, help='maximum normalized payload bytes in a run')
    p.add_argument('--run-records', type=int, default=65536, help='maximum records in a run')
    p.add_argument('--max-record-bytes', type=int, help='per-record bytes including LF (default: min(run-bytes, 1 MiB))')
    p.add_argument('--fan-in', type=int, default=16, help='maximum input runs open per merge')
    p.add_argument('--merge-bytes', type=int, help='optional retained raw merge heads byte cap (conservative)')
    p.add_argument('--temp-bytes', type=int, help='optional live logical byte cap across scratch runs')
    p.add_argument('--temp-dir', type=Path, help='existing directory for private scratch (default: system temp)')
    a = p.parse_args(argv)
    if a.max_record_bytes is None:
        a.max_record_bytes = min(a.run_bytes, 1024*1024)
    if not (1 <= a.max_record_bytes <= a.run_bytes and a.max_record_bytes < sys.maxsize - 1
            and a.run_records > 0 and a.fan_in >= 2 and (a.temp_bytes is None or a.temp_bytes >= 0)
            and (a.merge_bytes is None or a.merge_bytes >= 0)):
        p.error('require 1 <= max-record-bytes <= run-bytes, positive run-records, fan-in >= 2 and nonnegative merge-bytes/temp-bytes')
    try:
        stats = execute(a)
    except (OSError, ValueError, OverflowError) as exc:
        p.exit(1, f'quill-sort: {exc}\n')
    except KeyboardInterrupt:
        p.exit(130, 'quill-sort: interrupted\n')
    print(json.dumps(asdict(stats), sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
