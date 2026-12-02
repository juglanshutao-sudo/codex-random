#!/usr/bin/env python3
"""Batch OBO identifier migration with per-annotation review evidence."""
import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile

from ontology import InputError, Ontology, resolve


ASPECTS = {'cellular_component': 'C', 'biological_process': 'P', 'molecular_function': 'F'}
GO_ID = re.compile(r'GO:[0-9]{7}\Z')
REPORT_FIELDS = ['record', 'source_line', 'input_id', 'status', 'output_id', 'reasons',
                 'endpoints', 'consider', 'context_json', 'candidate_details_json']


class DigestReader(io.RawIOBase):
    """Hash the physical input bytes, including gzip headers and trailers."""

    def __init__(self, source):
        super().__init__()
        self.source = source
        self.hasher = hashlib.sha256()

    def readable(self):
        return True

    def readinto(self, dest):
        size = self.source.readinto(dest)
        if size:
            self.hasher.update(memoryview(dest)[:size])
        return size


@contextmanager
def open_source(path):
    with ExitStack() as files:
        raw = files.enter_context(path.open('rb', buffering=0))
        hashed = DigestReader(raw)
        binary = files.enter_context(io.BufferedReader(hashed))
        if path.suffix.lower() == '.gz':
            binary = files.enter_context(gzip.GzipFile(fileobj=binary, mode='rb'))
        decoded = files.enter_context(io.TextIOWrapper(binary, encoding='utf-8-sig', newline=''))
        yield decoded, hashed.hasher


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def tsv_writer(handle):
    return csv.writer(handle, delimiter='\t', lineterminator='\n')


def migrate_tsv(source, dest, column, process):
    reader = csv.reader(source, delimiter='\t', strict=True)
    writer = tsv_writer(dest)
    header = next(reader, None)
    if not header or column not in header:
        raise InputError(f'TSV header: missing ID column {column!r}')
    if any(not field for field in header) or len(set(header)) != len(header):
        raise InputError('TSV header: column names must be nonempty and unique')
    idx = header.index(column)
    writer.writerow(header)
    while True:
        line = reader.line_num + 1
        try:
            row = next(reader, None)
        except csv.Error as exc:
            raise InputError(f'TSV line {line}: {exc}') from exc
        if row is None:
            break
        if len(row) != len(header):
            raise InputError(f'TSV line {line}: expected {len(header)} fields, got {len(row)}')
        context = {key: value for key, value in zip(header, row) if key != column}
        row[idx] = process(line, row[idx], context, None)
        writer.writerow(row)


def migrate_gaf(source, dest, process):
    version = False
    for line, raw in enumerate(source, 1):
        if raw.startswith('!gaf-version:'):
            if line != 1 or raw.partition(':')[2].strip() != '2.2':
                raise InputError(f'GAF line {line}: expected !gaf-version: 2.2 on first line')
            version = True
        if not version:
            raise InputError('GAF line 1: expected !gaf-version: 2.2')
        if raw.startswith('!') or not raw.strip():
            dest.write(raw)
            continue
        content = raw.rstrip('\r\n')
        row = content.split('\t')
        if len(row) != 17:
            raise InputError(f'GAF line {line}: expected 17 fields, got {len(row)}')
        context = dict(zip(('db', 'object', 'symbol', 'relation'), row[:4]))
        context.update(reference=row[5], evidence=row[6], aspect=row[8], assigned_by=row[14])
        row[4] = process(line, row[4], context, row[8])
        dest.write('\t'.join(row) + raw[len(content):])
    if not version:
        raise InputError('GAF line 1: empty file')


def migrate(ontology, ontology_hash, args):
    fmt = args.format
    if fmt == 'auto':
        filename = args.annotations.name.lower().removesuffix('.gz')
        fmt = 'gaf' if filename.endswith('.gaf') else 'tsv'
    if fmt == 'gaf' and args.column:
        raise InputError('--column applies to TSV only')
    dest = args.out
    if dest.exists() or dest.is_symlink():
        raise InputError(f'output path already exists: {dest}')
    if not dest.parent.is_dir():
        raise InputError(f'output parent directory does not exist: {dest.parent}')
    counts = Counter()
    cache = {}
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix='.term-ferry-') as temp:
        staging = Path(temp) / 'bundle'
        staging.mkdir()
        with ExitStack() as files:
            def output(name):
                return files.enter_context((staging / name).open('w', encoding='utf-8', newline=''))

            annotations = output(f'annotations.{fmt}')
            mapping = tsv_writer(output('mapping.tsv'))
            review = tsv_writer(output('review.tsv'))
            traces = output('traces.jsonl')
            for table in (mapping, review):
                table.writerow(REPORT_FIELDS)
            record = 0

            def process(line, identifier, context, aspect):
                nonlocal record
                record += 1
                if identifier not in cache:
                    trace = resolve(ontology, identifier)
                    traces.write(compact(trace) + '\n')
                    cache[identifier] = {key: trace[key] for key in
                                         ('status', 'target', 'reasons', 'endpoints', 'suggestions', 'candidate_details')}
                decision = cache[identifier]
                status, target = decision['status'], decision['target']
                reasons = list(decision['reasons'])
                if aspect is not None and target is not None:
                    if not GO_ID.fullmatch(target):
                        reasons.append('gaf_non_go_target')
                    expected = ASPECTS.get(ontology.terms[target].namespace)
                    if expected is None or expected != aspect:
                        reasons.append('gaf_aspect_mismatch')
                    if reasons:
                        target, status = None, 'review'
                output_id = target or identifier
                row = [record, line, identifier, status, output_id, '|'.join(reasons),
                       '|'.join(decision['endpoints']), '|'.join(decision['suggestions']), compact(context),
                       compact(decision['candidate_details'])]
                mapping.writerow(row)
                if status == 'review':
                    review.writerow(row)
                counts[status] += 1
                return output_id

            source, annotations_hash = files.enter_context(open_source(args.annotations))
            if fmt == 'gaf':
                migrate_gaf(source, annotations, process)
            else:
                migrate_tsv(source, annotations, args.column or 'term_id', process)
        manifest = {'schema': 1, 'format': fmt, 'id_column': 5 if fmt == 'gaf' else args.column or 'term_id',
                    'ontology': {'file': args.obo.name, 'sha256': ontology_hash, **ontology.metadata},
                    'annotations': {'file': args.annotations.name, 'sha256': annotations_hash.hexdigest()},
                    'counts': {k: counts[k] for k in ('current', 'migrated', 'review')},
                    'records': sum(counts.values()), 'distinct_ids': len(cache)}
        (staging / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
                                                encoding='utf-8')
        staging.rename(dest)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description='Trace and migrate annotation IDs against a local OBO snapshot.')
    sub = parser.add_subparsers(dest='command', required=True)
    inspect = sub.add_parser('inspect', help='explain an ID as JSON, including branches and source lines')
    inspect.add_argument('obo', type=Path, help='local OBO file, optionally gzip-compressed')
    inspect.add_argument('identifier', help='historical, alternate, or current identifier')
    batch = sub.add_parser('migrate', help='export migrated annotations, mappings and the review queue')
    batch.add_argument('obo', type=Path, help='local OBO file or .obo.gz')
    batch.add_argument('annotations', type=Path, help='headered TSV or GAF 2.2 file, optionally .gz')
    batch.add_argument('--out', type=Path, required=True, help='new report directory in an existing parent')
    batch.add_argument('--format', choices=['auto', 'tsv', 'gaf'], default='auto',
                       help='default: infer GAF from .gaf or .gaf.gz, otherwise TSV')
    batch.add_argument('--column', help='TSV ID column name (default: term_id)')
    batch.add_argument('--fail-on-review', action='store_true',
                       help='publish complete report and exit 3 when review rows remain')
    args = parser.parse_args(argv)
    try:
        with open_source(args.obo) as (source, ontology_hash):
            ontology = Ontology.read(source)
        if args.command == 'inspect':
            print(json.dumps(resolve(ontology, args.identifier), ensure_ascii=False, indent=2))
        else:
            report = migrate(ontology, ontology_hash.hexdigest(), args)
            print(f"{args.out} | {report['records']} rows | " +
                  ', '.join(f'{count} {status}' for status, count in report['counts'].items()))
            if args.fail_on_review and report['counts']['review']:
                return 3
    except (OSError, EOFError, UnicodeError, InputError, csv.Error) as exc:
        print(f'term-ferry: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
