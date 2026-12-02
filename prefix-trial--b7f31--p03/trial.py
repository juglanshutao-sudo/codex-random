"""Deterministic paired measurements of trie path compression."""
import argparse
import csv
import gzip
import io
import json
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path
from random import Random

from indexes import build, compress, lookup, node_count

SEEDS = (13, 29, 53, 97)
STEMS = (0, 4, 8, 12, 16)
KINDS = ('hit', 'early', 'late', 'truncated')
MEASURES = ('dispatches', 'label_comparisons', 'inspections')
METRICS = tuple(f'{tree}_{m}' for tree in ('trie', 'radix', 'delta') for m in MEASURES)
KEYS = ('seed', 'stem')
PAIR_FIELDS = (*KEYS, 'key_id', 'kind', 'query', 'found', *METRICS)


def dictionary(seed, stem):
    """Same codepoint reservoir for each stem level of a given seed."""
    rng = Random(seed)
    alphabet = 'abcdef'
    prefix = ''.join(rng.choice(alphabet) for _ in range(16))
    tails = [''.join(rng.choice(alphabet) for _ in range(17)) for _ in range(128)]
    return [prefix[:stem] + format(i, '07b') + tail[:17-stem] for i, tail in enumerate(tails)]


def queries(word):
    return zip(KINDS, (word, '#' + word[1:], word[:-1] + '#', word[:-1]))


def compare(plain, radix, query, expected):
    row = {'found': int(expected)}
    for name, index in [('trie', plain), ('radix', radix)]:
        measurement = lookup(index, query)
        if measurement.found != expected:
            raise RuntimeError(f'{name} disagrees with set oracle on {query!r}')
        for metric in MEASURES:
            row[f'{name}_{metric}'] = getattr(measurement, metric)
    for metric in MEASURES:
        row[f'delta_{metric}'] = row[f'trie_{metric}'] - row[f'radix_{metric}']
    return row


def run_grid(out):
    summary_fields = (*KEYS, 'kind', 'pairs', 'trie_nodes', 'radix_nodes', *METRICS)
    verdict = {'H1': True, 'H2': True, 'H3': True, 'pairs': 0}
    with (out / 'pairs.csv.gz').open('wb') as binary, \
         gzip.GzipFile(fileobj=binary, filename='', mode='wb', mtime=0) as gz, \
         io.TextIOWrapper(gz, encoding='utf-8', newline='') as pair_file, \
         (out / 'summary.csv').open('w', encoding='utf-8', newline='') as summary_file:
        pair_writer = csv.DictWriter(pair_file, PAIR_FIELDS)
        summary_writer = csv.DictWriter(summary_file, summary_fields)
        pair_writer.writeheader()
        summary_writer.writeheader()
        for seed in SEEDS:
            previous_saving = None
            for stem in STEMS:
                words = dictionary(seed, stem)
                oracle = set(words)
                plain = build(words)
                radix = compress(plain)
                sizes = {'trie_nodes': node_count(plain), 'radix_nodes': node_count(radix)}
                saving = sizes['trie_nodes'] - sizes['radix_nodes']
                if previous_saving is not None and saving >= previous_saving:
                    verdict['H1'] = False
                previous_saving = saving
                totals = {kind: defaultdict(int) for kind in KINDS}
                for key_id, word in enumerate(words):
                    for kind, query in queries(word):
                        expected = query in oracle
                        if expected != (kind == 'hit'):
                            raise RuntimeError(f'invalid {kind} fixture {query!r}')
                        pair = compare(plain, radix, query, expected)
                        pair_writer.writerow(dict(seed=seed, stem=stem, key_id=key_id, kind=kind,
                                                  query=query, **pair))
                        verdict['pairs'] += 1
                        for field in METRICS:
                            totals[kind][field] += pair[field]
                        same = pair['trie_inspections'] == pair['radix_inspections']
                        fewer = pair['trie_dispatches'] > pair['radix_dispatches']
                        if kind == 'hit':
                            verdict['H2'] &= same and fewer
                        elif kind == 'late':
                            verdict['H3'] &= same and fewer
                        elif kind == 'early':
                            verdict['H3'] &= (pair['trie_dispatches'] == pair['radix_dispatches'] == 1
                                              and pair['trie_label_comparisons'] == pair['radix_label_comparisons'] == 0)
                for kind in KINDS:
                    means = {field: totals[kind][field] / len(words) for field in METRICS}
                    summary_writer.writerow(dict(seed=seed, stem=stem, kind=kind, pairs=len(words),
                                                 **sizes, **means))
    chain = ['a' * n for n in range(1, 25)]
    plain = build(chain)
    radix = compress(plain)
    verdict['terminal_chain_nodes'] = [node_count(plain), node_count(radix)]
    (out / 'results.json').write_text(json.dumps(verdict, indent=2) + '\n')
    return verdict


def read_inputs(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError('input must be an object containing words and queries')
    for name in ('words', 'queries'):
        values = data.get(name)
        if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
            raise ValueError(f'{name} must be an array of strings')
    return data['words'], data['queries']


def inspect(path):
    words, inputs = read_inputs(path)
    oracle = set(words)
    plain = build(oracle)
    radix = compress(plain)
    return {'unique_keys': len(oracle), 'trie_nodes': node_count(plain), 'radix_nodes': node_count(radix),
            'queries': [dict(query=query, **compare(plain, radix, query, query in oracle)) for query in inputs]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    run = subs.add_parser('run', help='write paired data, summary, verdict to a NEW directory')
    run.add_argument('out', type=Path)
    custom = subs.add_parser('inspect', help='compare your own UTF-8 JSON word/query arrays')
    custom.add_argument('input', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'inspect':
            result = inspect(args.input)
        else:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.mkdir()
            try:
                with tempfile.TemporaryDirectory(dir=args.out) as temp:
                    staging = Path(temp)
                    result = run_grid(staging)
                    for item in staging.iterdir():
                        item.rename(args.out / item.name)
            except BaseException:
                shutil.rmtree(args.out)
                raise
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(2, f'prefix-trial: {error}\n')


if __name__ == '__main__':
    main()
