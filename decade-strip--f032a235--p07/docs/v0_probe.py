"""Probe integer scaling and date alignment against the separately published CSV."""
import csv
import hashlib
from decimal import Decimal
from pathlib import Path

samples = Path(__file__).resolve().parents[1] / 'samples'
source = (samples / 'TP_BELE.rwl').read_bytes()
expected = {}
with (samples / 'hf407-03-bele.csv').open() as f:
    for row in csv.DictReader(f):
        expected[row['core'], int(row['year'])] = Decimal(row['rw'])
observed = {}
for line in source.decode('ascii').splitlines():
    core, year, *words = line.split()
    for i, word in enumerate(words):
        if word != '-9999':
            observed[core, int(year) + i] = Decimal(word) / 1000
if expected != observed:
    raise SystemExit('HF407 annual reference mismatch')
print('raw SHA-256', hashlib.sha256(source).hexdigest())
print('annual keys and millimetres match:', len(observed))
print('first', observed['TP2058e', 1933], 'mm; zero in 2003', observed['TP2058e', 2003])
