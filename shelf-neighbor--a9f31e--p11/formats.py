"""Reader-local storage. Never replace a source, ledger revision or model."""
import csv
import hashlib
import io
import json
import os
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

FIELDS = ('event_id', 'date', 'reader', 'item')
WEEKDAYS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
DATA_MD5 = '8de0003e4c82f66879859f9594fe068b'


@contextmanager
def new_output(path):
    path = Path(path)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                     dir=path.parent, delete=False) as f:
        tmp = f.name
        try:
            yield f
            f.flush()
            os.fsync(f.fileno())
            os.link(tmp, path)
        finally:
            os.unlink(tmp)


def save_json(path, data):
    with new_output(path) as f:
        json.dump(data, f, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')


def read_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def iso_day(text):
    day = date.fromisoformat(text)
    if str(day) != text:
        raise ValueError('expected ISO calendar date YYYY-MM-DD')
    return day


@dataclass(frozen=True)
class Event:
    event_id: str
    day: date
    reader: str
    item: str


def load_events(path):
    raw = Path(path).read_bytes()
    events = []
    seen = set()
    rows = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    if rows.fieldnames is None or set(rows.fieldnames) != set(FIELDS) or len(rows.fieldnames) != 4:
        raise ValueError('expected event_id,date,reader,item columns')
    for line, row in enumerate(rows, 2):
        if None in row or any(not row[k] or row[k] != row[k].strip() for k in FIELDS):
            raise ValueError(f'row {line}: missing field, extra field or surrounding whitespace')
        if row['event_id'] in seen:
            raise ValueError(f'row {line}: duplicate event_id')
        try:
            day = iso_day(row['date'])
        except ValueError as e:
            raise ValueError(f'row {line}: invalid calendar date') from e
        seen.add(row['event_id'])
        events.append(Event(row['event_id'], day, row['reader'], row['item']))
    return events, hashlib.sha256(raw).hexdigest()


def convert_zenodo(source, output):
    raw = Path(source).read_bytes()
    if hashlib.md5(raw).hexdigest() != DATA_MD5:
        raise ValueError('source MD5 differs from Zenodo record 19692688')
    rows = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    with new_output(output) as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(FIELDS)
        for n, row in enumerate(rows, 1):
            day = datetime.strptime(row['borrow_date'], '%m/%d/%Y').date()
            if day.month != int(row['month']) or WEEKDAYS[day.weekday()] != row['day_of_week']:
                raise ValueError(f'source row {n}: inconsistent date')
            if not 0 <= int(row['hour_of_day']) <= 23:
                raise ValueError(f'source row {n}: invalid hour')
            writer.writerow([f'z{n}', day.isoformat(), row['user_id'], row['book_id']])
    return {'converted': n, 'source_md5': DATA_MD5}


def exclusions(path, digest, events):
    if not path:
        return set()
    revision = read_json(path)
    if revision.get('format') != 'shelf-corrections/1' or revision.get('source_sha256') != digest:
        raise ValueError('ledger format or source fingerprint mismatch')
    ids = revision['excluded']
    if not isinstance(ids, list) or not all(isinstance(x,str) for x in ids):
        raise ValueError('invalid exclusion list')
    result = set(ids)
    if result - {e.event_id for e in events}:
        raise ValueError('unknown event in ledger')
    return result
