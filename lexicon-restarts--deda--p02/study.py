"""Repeat the paired disk-format and point-lookup experiment; CSV on stdout."""
import csv
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from lexicon import build, Lexicon, HEADER


def corpora():
    yield 'hierarchy', [f'archive/telescope/sector-{i//64:02}/frame-{i:04}'.encode()
                        for i in range(4096)]
    yield 'single-byte', [bytes([i]) for i in range(256)]


def trace(words):
    rng = random.Random(3119)
    queries = []
    for _ in range(2048):
        queries.extend([rng.choice(words), rng.choice(words) + b'\x00'])
    rng.shuffle(queries)
    return queries


def measure(path, words, queries, step, front):
    oracle = {word: i for i, word in enumerate(words)}
    path.write_bytes(build(words, step, front))
    index = Lexicon(path.read_bytes())
    restored, encoded, probes, sequential, hits = [], 0, 0, 0, 0
    for query in queries:
        rank, c = index.lookup(query)
        if rank != oracle.get(query):
            raise AssertionError((query, rank, oracle.get(query)))
        hits += rank is not None
        restored.append(c.restored_bytes)
        encoded += c.encoded_bytes
        probes += c.probes
        sequential += c.sequential
    n = len(queries)
    directory = 4 * index.groups
    total = path.stat().st_size
    return (total, HEADER.size, directory, total - HEADER.size - directory,
            n, hits, sum(restored)/n, sorted(restored)[(95*n + 99)//100 - 1],
            encoded/n, probes/n, sequential/n)


def main():
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('corpus', 'mode', 'k', 'bytes', 'header', 'directory', 'records',
                     'queries', 'hits', 'restored_mean', 'restored_p95', 'encoded_mean',
                     'probes_mean', 'sequential_mean'))
    with TemporaryDirectory() as folder:
        for label, words in corpora():
            queries = trace(words)
            for front in [False, True]:
                for step in [1, 4, 16, 64]:
                    metrics = measure(Path(folder)/'test.lxr', words, queries, step, front)
                    writer.writerow([label, 'front' if front else 'plain', step, *metrics])


if __name__ == '__main__':
    main()
