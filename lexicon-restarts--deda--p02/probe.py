"""Independent pre-build size ledger for four terms in two groups."""
from struct import pack

words = [b'ant', b'ante', b'bee', b'beet']
# Two restart offsets plus one record per term. Excludes the shared header.
raw = [pack('<H', len(w)) + w for w in words]
front = [pack('<HH', p, len(w) - p) + w[p:]
         for w, p in zip(words, [0, 3, 0, 3])]
for name, records in [('plain', raw), ('front', front)]:
    print(name, 'directory', 8, 'record_bytes', [len(r) for r in records],
          'total_excluding_header', 8 + sum(map(len, records)))
assert sum(map(len, front)) > sum(map(len, raw))
