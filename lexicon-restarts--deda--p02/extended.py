"""Post-review sensitivity study. Both distributions use identical paired indexes."""
import csv
import hashlib
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

from study import corpora, measure, trace


def hotspots(words):
    rng = random.Random(3119)
    heads = words[::64]
    return [rng.choice(heads) + (b'\0' if i % 2 else b'') for i in range(4096)]


def main():
    path = Path(__file__).parent / 'data' / 'zones-2026c.txt'
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != 'ec9a80be2ba5f2757260846b0dbf9b5185c1aeb08eb9bc8489f73ea948cb7b80':
        raise ValueError('zone corpus fingerprint mismatch')
    zones = data.splitlines()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('corpus', 'words', 'trace', 'mode', 'k', 'total_bytes', 'queries', 'hits',
                     'mean_key_bytes', 'p95_key_bytes', 'mean_directory_bytes',
                     'mean_record_header_bytes', 'mean_suffix_bytes', 'mean_encoded_bytes',
                     'mean_sequential_keys'))
    with TemporaryDirectory() as tmp:
        for label, words in (next(corpora()), ('zones-2026c', zones)):
            for distribution, queries in [('uniform', trace(words)), ('heads', hotspots(words))]:
                for front in (False, True):
                    for step in (1, 4, 16, 64):
                        row = measure(Path(tmp) / 'test.lxr', words, queries, step, front)
                        total, _, _, _, n, hits, restored, p95, encoded, probes, seq = row
                        directory = probes * 4
                        fields = (probes + seq) * (4 if front else 2)
                        suffix = encoded - directory - fields
                        writer.writerow([label, len(words), distribution,
                                         'front' if front else 'plain', step, total, n,
                                         hits, restored, p95, directory, fields, suffix,
                                         encoded, seq])


if __name__ == '__main__':
    main()
