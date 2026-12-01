"""Validated line input, versioned JSON and exclusive creation of complete files."""
import csv
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

RESERVED = {'document','line','split','truth'}


def read_rows(path, sources, labeled=False):
    if len(sources) not in (2, 3) or len(set(sources)) != len(sources) or RESERVED.intersection(sources):
        raise ValueError('use two or three distinct non-reserved source names')
    required = set(sources) | {'document', 'line'}
    if labeled:
        required.update({'split','truth'})
    with Path(path).open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream, delimiter='\t', strict=True)
        header = reader.fieldnames or []
        if required.difference(header) or len(header) != len(set(header)):
            raise ValueError(f'expected unique headers including {sorted(required)}')
        rows = list(reader)
    if not rows:
        raise ValueError('empty input')
    seen = set()
    assignments = {}
    for r in rows:
        if None in r or None in r.values():
            raise ValueError('incorrect number of TSV fields')
        key = r['document'],r['line']
        if not all(key) or key in seen:
            raise ValueError(f'empty or duplicate document/line key {key!r}')
        seen.add(key)
        for k in required:
            if any(ord(c) < 32 or ord(c) == 127 for c in r[k]):
                raise ValueError(f'control character in {key!r} field {k!r}')
            if len(r[k]) > 512:
                raise ValueError(f'field exceeds 512 code points at {key!r}')
        if labeled:
            partition = r['split']
            if partition not in ('train','calibration','test'):
                raise ValueError(f'unknown partition {partition!r}')
            if assignments.setdefault(key[0], partition) != partition:
                raise ValueError(f'document {key[0]} spans partitions')
    return rows


def load(path, expected):
    value = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(value, dict) or value.get('format') != expected:
        raise ValueError(f'expected {expected} file')
    return value


def save(path, data, raw=False):
    """Hard-link staged file for atomic no-clobber publication on local filesystems."""
    path = Path(path)
    body = data if raw else json.dumps(data, ensure_ascii=False, separators=(',',':')) + '\n'
    with NamedTemporaryFile(mode='w', dir=path.parent, encoding='utf-8', delete=False) as temp:
        staged = temp.name
        try:
            temp.write(body)
            temp.flush()
            os.link(staged, path)
        finally:
            os.unlink(staged)
