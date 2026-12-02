"""Formula oracles use prefix membership, never tree edges or tree lookup."""
import csv
import gzip
import unittest
from collections import defaultdict
from pathlib import Path
from random import Random

from indexes import build, compress, lookup, node_count

ROOT = Path(__file__).parent


def prefix_sets(words):
    children = defaultdict(set)
    prefixes = {''}
    for word in words:
        for length, char in enumerate(word):
            children[word[:length]].add(char)
            prefixes.add(word[:length+1])
    kept = {p for p in prefixes if p == '' or p in words or len(children[p]) != 1}
    return prefixes, kept


def expected_counts(query, prefixes, kept):
    length = next((n for n in range(1, len(query)+1) if query[:n] not in prefixes), len(query))
    dispatches = sum(query[:n] in kept for n in range(length))
    return length, dispatches, length - dispatches


class PairedEffects(unittest.TestCase):
    def test_saved_pairs_and_means(self):
        totals = defaultdict(lambda: defaultdict(int))
        hits = defaultdict(set)
        with gzip.open(ROOT / 'evidence/main/pairs.csv.gz', 'rt') as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            if row['kind'] == 'hit':
                hits[row['seed'], row['stem']].add(row['query'])
        oracles = {key: prefix_sets(words) for key, words in hits.items()}
        for row in rows:
            key = row['seed'], row['stem']
            count, dispatch, labels = expected_counts(row['query'], *oracles[key])
            self.assertEqual((count, dispatch, labels), tuple(int(row[name]) for name in
                ('trie_dispatches', 'radix_dispatches', 'radix_label_comparisons')))
            group = totals[(key[0], key[1], row['kind'])]
            group['pairs'] += 1
            for metric in ('dispatches', 'label_comparisons', 'inspections'):
                delta = int(row['trie_' + metric]) - int(row['radix_' + metric])
                self.assertEqual(delta, int(row['delta_' + metric]))
                group[metric] += delta
        with (ROOT / 'evidence/main/summary.csv').open() as stream:
            for row in csv.DictReader(stream):
                group = totals[row['seed'], row['stem'], row['kind']]
                for metric in ('dispatches', 'label_comparisons', 'inspections'):
                    self.assertEqual(float(row['delta_' + metric]), group[metric] / group['pairs'])

    def test_unseen_topologies(self):
        rng = Random(71239)
        for _ in range(60):
            words = {'', 'a', 'aa', 'a' * 80}
            words.update(''.join(rng.choices('a茶b🍵', k=rng.randrange(9))) for _ in range(25))
            prefixes, kept = prefix_sets(words)
            plain = build(words)
            radix = compress(plain)
            self.assertEqual((node_count(plain), node_count(radix)), (len(prefixes), len(kept)))
            for word in words:
                variants = [word, word[:-1], word + '#']
                variants.extend(word[:n] + '#' + word[n+1:] for n in range(len(word)))
                for q in variants:
                    length, dispatches, labels = expected_counts(q, prefixes, kept)
                    observed = lookup(radix, q)
                    self.assertEqual((observed.found, observed.dispatches, observed.label_comparisons),
                                     (q in words, dispatches, labels))
                    self.assertEqual(lookup(plain, q).dispatches, length)


class SweepTests(unittest.TestCase):
    def test_exploratory_raw_pairs(self):
        from itertools import groupby
        from sweep import STEMS, vocabulary
        from trial import dictionary
        path = ROOT / 'evidence/sweep/positions.csv.gz'
        total = 0
        with gzip.open(path, 'rt') as stream:
            grouping = lambda row: (int(row['stem']), row['terminal_rule'])
            for (stem, rule), group in groupby(csv.DictReader(stream), grouping):
                leaves = dictionary(13, stem)
                prefixes, kept = prefix_sets(vocabulary(leaves, rule))
                seen = set()
                for row in group:
                    pos, key = int(row['position']), int(row['key_id'])
                    q = row['query']
                    self.assertEqual(q, leaves[key][:pos-1] + '#' + leaves[key][pos:])
                    self.assertEqual((int(row['found']), int(row['trie_dispatches'])), (0, pos))
                    inspected, dispatched, labels = expected_counts(q, prefixes, kept)
                    self.assertEqual((int(row['radix_inspections']), int(row['radix_dispatches']),
                                      int(row['radix_label_comparisons'])), (inspected, dispatched, labels))
                    if rule == 'closed':
                        self.assertEqual(int(row['delta_dispatches']), 0)
                    seen.add((pos, key))
                    total += 1
                self.assertEqual(len(seen), 24 * 128)
        self.assertEqual(total, 46080)

    def test_reproduce_exploratory_files(self):
        import tempfile
        from sweep import write_sweep
        stored = ROOT / 'evidence/sweep'
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            write_sweep(out)
            self.assertEqual((out / 'positions-summary.csv').read_bytes(),
                             (stored / 'positions-summary.csv').read_bytes())
            with gzip.open(out / 'positions.csv.gz') as a, gzip.open(stored / 'positions.csv.gz') as b:
                self.assertEqual(a.read(), b.read())
