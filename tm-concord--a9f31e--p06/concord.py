#!/usr/bin/env python3
"""Search TMX translation memories for a bilingual precedent."""
import argparse
import csv
import heapq
import json
import math
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from matching import Matcher
from memory import Inventory, read_pairs


def flows(variant, scope):
    if scope != 'subflows' and variant['text']:
        yield 'main', None, variant['text']
    if scope != 'main':
        for index, text in enumerate(variant['subflows'], 1):
            if text.strip():
                yield 'subflow', index, text


def search(files, source, target, query, mode, threshold, limit, scope='main'):
    matcher = Matcher(query, mode, threshold)
    heap = []
    scanned = []
    hits = 0
    for path in files:
        stats = Inventory()
        try:
            for pair in read_pairs(path, source.casefold(), target.casefold(), stats):
                for flow, index, text in flows(pair['source'], scope):
                    rank = matcher.rank(text)
                    if not rank:
                        continue
                    hits += 1
                    kind, score, proximity, label = rank
                    key = (kind, score, proximity, -hits)
                    if len(heap) == limit and key <= heap[0][0]:
                        continue
                    row = dict(pair, match=label, score=round(score, 6),
                               hit={'flow': flow, 'index': index, 'text': text})
                    if len(heap) == limit:
                        heapq.heapreplace(heap, (key, row))
                    else:
                        heapq.heappush(heap, (key, row))
        except (ET.ParseError, OSError, ValueError, LookupError) as exc:
            raise ValueError(f'{path}: {exc}') from exc
        scanned.append({'file': str(path), 'units': stats.units, 'pairs': stats.pairs,
                        'without_pair': stats.skipped, 'languages': dict(stats.languages),
                        'header_source': stats.header_source})
    return {'schema': 'tm-concord/2', 'scope': scope, 'query': query, 'from': source, 'to': target,
            'mode': mode, 'threshold': threshold, 'limit': limit, 'total_hits': hits,
            'files': scanned, 'results': [pair for _, pair in sorted(heap, reverse=True)]}


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'))


def render(report, style, stream):
    if style == 'json':
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    elif style == 'tsv':
        table = csv.writer(stream, dialect='excel-tab', lineterminator='\r\n')
        table.writerow(('match', 'score', 'source_lang', 'source', 'target_lang', 'target',
                        'file', 'unit', 'tuid', 'source_tuv', 'target_tuv', 'unit_props',
                        'source_props', 'target_props', 'source_subflows', 'target_subflows',
                        'hit_flow', 'hit_subflow', 'hit_text'))
        for pair in report['results']:
            src, dst = pair['source'], pair['target']
            table.writerow((pair['match'], pair['score'], src['lang'], src['text'], dst['lang'],
                            dst['text'], pair['file'], pair['unit'], pair['tuid'], src['index'],
                            dst['index'], compact(pair['props']), compact(src['props']),
                            compact(dst['props']), compact(src['subflows']), compact(dst['subflows']),
                            pair['hit']['flow'], pair['hit']['index'], pair['hit']['text']))
    else:
        print(f"{report['from']} → {report['to']}   {len(report['results'])} of "
              f"{report['total_hits']} matches", file=stream)
        for pair in report['results']:
            src, dst = pair['source'], pair['target']
            print(f"\n[{pair['match']} {pair['score']:.3f}] {pair['file']} · "
                  f"TU {pair['unit']} ({pair['tuid'] or 'no id'}) · "
                  f"TUV {src['index']} → {dst['index']}\n  {src['text']}\n  {dst['text']}", file=stream)
            if pair['hit']['flow'] == 'subflow':
                hit = pair['hit']
                print(f"  Source subflow {hit['index']}: {hit['text']}", file=stream)
            for index, text in enumerate(dst['subflows'], 1):
                print(f"  Target subflow {index}: {text}", file=stream)
        for item in report['files']:
            print(f"\n{item['file']} · {item['units']} units · {item['pairs']} bilingual pairs · "
                  f"{item['without_pair']} units without requested pair", file=stream)


def write_output(report, style, path):
    if path is None:
        render(report, style, sys.stdout)
        return
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                         dir=path.parent, delete=False) as stream:
            temp = stream.name
            render(report, style, stream)
        os.replace(temp, path)
    finally:
        if temp:
            Path(temp).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', metavar='FILE.tmx', type=Path)
    parser.add_argument('--from', dest='source', required=True, metavar='LANG')
    parser.add_argument('--to', dest='target', required=True, metavar='LANG')
    parser.add_argument('-q', '--query', required=True)
    parser.add_argument('--mode', choices=('auto', 'phrase', 'fuzzy'), default='auto')
    parser.add_argument('--scope', choices=('main', 'subflows', 'both'), default='main',
                        help='search main flow, embedded subflows, or both')
    parser.add_argument('--min-score', type=float, default=0.45, metavar='0..1')
    parser.add_argument('--limit', type=int, default=15, help='maximum rows retained (default 15)')
    parser.add_argument('--format', choices=('text', 'json', 'tsv'), default='text')
    parser.add_argument('-o', '--output', type=Path, help='atomically replace this output file')
    args = parser.parse_args(argv)
    if not args.source.strip() or not args.target.strip() or args.source.casefold() == args.target.casefold():
        parser.error('select two distinct non-empty language tags')
    if args.limit < 1 or not math.isfinite(args.min_score) or not 0 <= args.min_score <= 1:
        parser.error('limit must be positive and min-score between 0 and 1')
    try:
        if args.output and any(args.output.resolve() == p.resolve()
                               or (args.output.exists() and p.exists() and args.output.samefile(p))
                               for p in args.files):
            raise ValueError('output must be different from every input')
        report = search(args.files, args.source, args.target, args.query,
                        args.mode, args.min_score, args.limit, args.scope)
        write_output(report, args.format, args.output)
    except (ValueError, OSError, RecursionError) as exc:
        print(f'tm-concord: {exc}', file=sys.stderr)
        return 2
    return 0 if report['total_hits'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
