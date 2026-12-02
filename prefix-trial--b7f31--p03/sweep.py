"""Explore failures at every codepoint depth under matched terminal placements."""
import argparse
import csv
import gzip
import io
import tempfile
from pathlib import Path

from indexes import build, compress, node_count
from trial import METRICS, STEMS, compare, dictionary

RULES = ('leaves', 'every3', 'closed')
KEY_FIELDS = ('stem', 'terminal_rule', 'position')


def vocabulary(leaves, rule):
    lexicon = set(leaves)
    if rule != 'leaves':
        step = 3 if rule == 'every3' else 1
        for word in leaves:
            lexicon.update(word[:size] for size in range(step, len(word), step))
    return lexicon


def write_sweep(out):
    with (out / 'positions.csv.gz').open('wb') as binary, \
         gzip.GzipFile(fileobj=binary, filename='', mode='wb', mtime=0) as archive, \
         io.TextIOWrapper(archive, encoding='utf-8', newline='') as pair_file, \
         (out / 'positions-summary.csv').open('w', encoding='utf-8', newline='') as summary_file:
        paired = csv.DictWriter(pair_file, (*KEY_FIELDS, 'key_id', 'query', 'found', *METRICS))
        summary = csv.DictWriter(summary_file, (*KEY_FIELDS, 'pairs', 'unique_keys', 'trie_nodes',
                                                'radix_nodes', *METRICS))
        paired.writeheader()
        summary.writeheader()
        for stem in STEMS:
            leaves = dictionary(13, stem)
            for rule in RULES:
                lexicon = vocabulary(leaves, rule)
                plain = build(lexicon)
                radix = compress(plain)
                sizes = dict(unique_keys=len(lexicon), trie_nodes=node_count(plain),
                             radix_nodes=node_count(radix))
                for pos in range(len(leaves[0])):
                    group = dict(stem=stem, terminal_rule=rule, position=pos + 1)
                    totals = dict.fromkeys(METRICS, 0)
                    for key_id, word in enumerate(leaves):
                        query = word[:pos] + '#' + word[pos + 1:]
                        if query in lexicon:
                            raise RuntimeError('sentinel unexpectedly present in dictionary')
                        row = compare(plain, radix, query, False)
                        paired.writerow(dict(**group, key_id=key_id, query=query, **row))
                        for field in METRICS:
                            totals[field] += row[field]
                    means = {field: total / len(leaves) for field, total in totals.items()}
                    summary.writerow(dict(**group, pairs=len(leaves), **sizes, **means))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, help='new directory for positional data')
    out = parser.parse_args().out
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists():
            raise FileExistsError(f'output directory already exists: {out}')
        with tempfile.TemporaryDirectory(dir=out.parent) as temporary:
            stage = Path(temporary) / 'data'
            stage.mkdir()
            write_sweep(stage)
            out.mkdir()
            for file in stage.iterdir():
                file.rename(out / file.name)
        print(f'Wrote 46,080 pairs and 360 position summaries to {out}')
    except OSError as error:
        parser.exit(2, f'prefix-trial: {error}\n')


if __name__ == '__main__':
    main()
