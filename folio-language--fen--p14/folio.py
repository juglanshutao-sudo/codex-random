#!/usr/bin/env python3
"""Train a local language identifier and review a document passage by passage."""
import argparse
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

from model import Detector, calibrate, digest, documents, fit, label_ok, ledger, measured, rejection, scored


def packed(obj):
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False, sort_keys=True, allow_nan=False)


@contextmanager
def new_artifact(path):
    if os.path.lexists(path):
        raise ValueError(f'output already exists: {path}')
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        stage = Path(tmp.name)
    try:
        yield stage
        os.link(stage, path)
    finally:
        stage.unlink(missing_ok=True)


def train(args):
    data, held = documents(args.train), documents(args.calibration)
    used = ledger(held, ledger(data))
    tables = fit(data)
    rows = scored(Detector(tables), held)
    rule = calibrate(rows, tables, args.precision, args.policy)
    report = measured(rows, rule, tables)
    schema = 'folio-model/2' if 'by_language' in rule else 'folio-model/1'
    model = {'schema': schema, 'tables': tables, 'seen': used, 'rule': rule,
             'precision_target': args.precision, 'calibration': report}
    identity = digest(packed(model))
    with new_artifact(args.model) as stage:
        stage.write_text(packed({'sha256': identity, 'model': model}) + '\n', encoding='utf-8')
    return {'model_sha256': identity, 'languages': sorted(tables), 'rule': rule, 'calibration': report}


def restore(path):
    blob = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(blob, dict) or not isinstance(blob.get('model'), dict):
        raise ValueError('invalid model envelope')
    model = blob['model']
    if model.get('schema') not in ('folio-model/1', 'folio-model/2') or blob.get('sha256') != digest(packed(model)):
        raise ValueError('unsupported model or checksum mismatch')
    return model, blob['sha256']


def evaluate(args):
    model, _ = restore(args.model)
    test = documents(args.test)
    ledger(test, model['seen'])
    rows = scored(Detector(model['tables']), test)
    return measured(rows, model['rule'], model['tables'])


def paragraphs(text):
    start, offset, end = None, 0, 0
    for line in text.splitlines(keepends=True):
        if line.strip():
            if start is None:
                start = offset
            end = offset + len(line.rstrip('\r\n\v\f\x1c\x1d\x1e\x85\u2028\u2029'))
        elif start is not None:
            yield start, end, text[start:end]
            start = None
        offset += len(line)
    if start is not None:
        yield start, end, text[start:end]


def review(args):
    model, identity = restore(args.model)
    detector = Detector(model['tables'])
    source = args.source.read_bytes().decode('utf-8')
    meta = {'format': 'folio-review/1', 'source_name': args.source.name,
            'source_sha256': digest(source), 'model_sha256': identity, 'rule': model['rule']}
    with new_artifact(args.book) as stage, closing(sqlite3.connect(stage)) as db, db:
        db.executescript("""
            CREATE TABLE metadata (data TEXT NOT NULL);
            CREATE TABLE segments (id INTEGER PRIMARY KEY, start INTEGER, end INTEGER,
                                   text TEXT, evidence TEXT, suggestion TEXT);
            CREATE TABLE edits (rev INTEGER PRIMARY KEY, segment INTEGER REFERENCES segments(id),
                                label TEXT, note TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE INDEX segment_revisions ON edits(segment, rev);
        """)
        db.execute('INSERT INTO metadata VALUES (?)', (packed(meta),))
        count = 0
        for count, (start, end, segment) in enumerate(paragraphs(source), 1):
            score = detector.score(segment)
            score['reasons'] = rejection(score, model['rule'])
            selected = model['rule'].get('by_language', {}).get(score['best'], model['rule'])
            score['applied_rule'] = {k: selected[k] for k in ('min_letters', 'min_margin', 'max_bits')}
            suggestion = None if score['reasons'] else score['best']
            db.execute('INSERT INTO segments VALUES (?,?,?,?,?,?)',
                       (count, start, end, segment, packed(score), suggestion))
        if not count:
            raise ValueError('the document has no nonblank paragraph')
    return {'segments': count, **meta}


@contextmanager
def notebook(path, mode):
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=' + mode, uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute('BEGIN IMMEDIATE' if mode == 'rw' else 'BEGIN')
        record = db.execute('SELECT data FROM metadata').fetchone()
        meta = json.loads(record[0]) if record else {}
        if meta.get('format') != 'folio-review/1':
            raise ValueError('unsupported review notebook')
        yield db, meta


def listing(args):
    with notebook(args.book, 'ro') as (db, meta):
        where = ' WHERE id=?' if args.segment is not None else ''
        params = (args.segment,) if where else ()
        matched = False
        for row in db.execute('SELECT * FROM segments' + where + ' ORDER BY id', params):
            matched = True
            history = [dict(edit) for edit in db.execute(
                'SELECT rev,label,note,at FROM edits WHERE segment=? ORDER BY rev', (row['id'],))]
            override = history[-1]['label'] if history else None
            record = dict(row)
            record.update(evidence=json.loads(record['evidence']), final=override or row['suggestion'],
                          history=history, model_sha256=meta['model_sha256'], rule=meta['rule'],
                          source_sha256=meta['source_sha256'])
            print(packed(record))
        if not matched:
            raise ValueError(f'unknown segment: {args.segment}')


def edit(args):
    if args.label is not None and not label_ok(args.label):
        raise ValueError('invalid language tag; examples are en, pt-br, und, mul')
    with notebook(args.book, 'rw') as (db, _):
        if not db.execute('SELECT 1 FROM segments WHERE id=?', (args.segment,)).fetchone():
            raise ValueError(f'unknown segment: {args.segment}')
        rev = db.execute('INSERT INTO edits(segment,label,note) VALUES (?,?,?)',
                         (args.segment, args.label, args.note)).lastrowid
    return {'revision': rev, 'segment': args.segment, 'override': args.label}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for cmd, handler, files in (
        ('train', train, ('train', 'calibration', 'model')),
        ('evaluate', evaluate, ('model', 'test')),
        ('review', review, ('model', 'source', 'book')),
        ('show', listing, ('book',)),
        ('edit', edit, ('book',))):
        cli = commands.add_parser(cmd)
        cli.set_defaults(handler=handler)
        for key in files:
            cli.add_argument(key, type=Path)
        if cmd == 'train':
            cli.add_argument('--policy', choices=('per-language', 'pooled'), default='pooled',
                             help='learn one shared gate (default) or permit supported per-winner gates')
            cli.add_argument('--precision', type=float, default=.95, help='minimum observed calibration precision (default .95)')
        if cmd == 'show':
            cli.add_argument('--segment', type=int, help='single segment number, starting at 1')
        if cmd == 'edit':
            cli.add_argument('segment', type=int)
            group = cli.add_mutually_exclusive_group(required=True)
            group.add_argument('--label', help='human language tag, including und or mul')
            group.add_argument('--reset', action='store_true', help='restore the model suggestion')
            cli.add_argument('--note', default='', help='reason to store with this revision')
    args = parser.parse_args()
    try:
        result = args.handler(args)
        if result is not None:
            print(packed(result))
        return 0
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(f'folio: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
