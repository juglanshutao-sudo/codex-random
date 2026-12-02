"""Measure bytes returned by file.read on a deterministic repeated-query workload."""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
import platform
import random
import tempfile
from contextlib import ExitStack
from pathlib import Path

from block_atlas import EOF, RangeReader, encode_index, extract, scan
from fixtures.make import member


class Counter:
    def __init__(self, file):
        self.file = file
        self.bytes = 0

    def __getattr__(self, name):
        return getattr(self.file, name)

    def read(self, size=-1):
        part = self.file.read(size)
        self.bytes += len(part)
        return part


def make_inputs(root):
    archive = root / 'catalog.bgz'
    original = bytearray()
    with archive.open('wb') as out:
        for i in range(8192):
            data = hashlib.sha256(i.to_bytes(4, 'little')).digest() * 8
            original.extend(data)
            out.write(member(data))
        out.write(EOF)
    index = root / 'catalog.gzi'
    with archive.open('rb') as source:
        pairs, _ = scan(source)
    index.write_bytes(encode_index(pairs))
    return archive, index, original


def measure(archive, index, data, queries, single, repeated):
    digest = hashlib.sha256()
    rows = []
    with archive.open('rb') as bgz, index.open('rb') as idx:
        source, side = Counter(bgz), Counter(idx)
        reader = RangeReader(source, side) if repeated else None
        archive_bytes = index_bytes = 0
        for number, (start, length) in enumerate(queries):
            out = io.BytesIO()
            if repeated:
                reader.extract(start, length, out)
            else:
                idx.seek(0)
                single(source, side, start, length, out)
            actual = out.getvalue()
            if actual != data[start:start + length]:
                raise AssertionError(f'wrong bytes at query {number}')
            digest.update(actual)
            rows.append((number, start, length, side.bytes - index_bytes, source.bytes - archive_bytes))
            index_bytes, archive_bytes = side.bytes, source.bytes
    return rows, {'index_bytes_read': index_bytes, 'archive_bytes_read': archive_bytes,
                  'result_sha256': digest.hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, help='optional V1 block_atlas.py for historical comparison')
    parser.add_argument('--rows', type=Path, help='save exact per-query measurements as TSV')
    args = parser.parse_args()
    single = extract
    baseline = 'fresh reader per call'
    if args.baseline:
        spec = importlib.util.spec_from_file_location('historical_atlas', args.baseline)
        historical = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(historical)
        single = historical.extract
        baseline = 'V1 source ' + hashlib.sha256(args.baseline.read_bytes()).hexdigest()
    rng = random.Random(20261201)
    queries = []
    for _ in range(64):
        start = rng.randrange(8191) * 256
        queries.extend((start + offset, length) for offset, length in ((19, 13), (39, 9), (254, 7), (265, 12)))
    with tempfile.TemporaryDirectory() as temp, ExitStack() as writers:
        archive, index, data = make_inputs(Path(temp))
        summary = {'python': platform.python_version(), 'baseline': baseline, 'blocks': 8192,
                   'queries': len(queries), 'seed': 20261201, 'uncompressed_bytes': len(data),
                   'index_file_bytes': index.stat().st_size, 'archive_file_bytes': archive.stat().st_size}
        if args.rows:
            sink = csv.writer(writers.enter_context(args.rows.open('w', newline='')), delimiter='\t', lineterminator='\n')
            sink.writerow(('mode', 'query', 'offset', 'length', 'index_bytes_read', 'archive_bytes_read'))
        for name, reuse in (('single', False), ('reused', True)):
            rows, summary[name] = measure(archive, index, data, queries, single, reuse)
            if args.rows:
                sink.writerows((name, *row) for row in rows)
        print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
