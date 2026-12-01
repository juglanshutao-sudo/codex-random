#!/usr/bin/env python3
"""Shelf Neighbor: local, auditable recommendations for anonymous loan events."""
import argparse
import csv
import json
import sys
from evaluate import evaluate
from formats import convert_zenodo, exclusions, iso_day, load_events, save_json
from model import Shelf, train


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError('K must be positive')
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='cmd', required=True)
    p = subs.add_parser('convert', help='convert the pinned Ibrahim Zenodo CSV')
    p.add_argument('source')
    p.add_argument('out')
    p = subs.add_parser('mark', help='write a new correction ledger revision')
    p.add_argument('events')
    p.add_argument('out')
    p.add_argument('event_id', nargs='+')
    p.add_argument('--previous', help='existing ledger from the same source CSV')
    p.add_argument('--restore', action='store_true')
    p = subs.add_parser('fit', help='train up to, but excluding, the given day')
    p.add_argument('events')
    p.add_argument('out')
    p.add_argument('--cutoff', type=iso_day, required=True)
    p.add_argument('--ledger')
    for cmd, name in [('recommend','reader'), ('related','item'), ('evaluate','events')]:
        p = subs.add_parser(cmd)
        p.add_argument('model')
        p.add_argument(name)
        p.add_argument('-k', type=positive, default=10)
        if cmd == 'evaluate':
            p.add_argument('--strata', action='store_true', help='stratify all held events by reach and training support')
    args = parser.parse_args(argv)
    if args.cmd == 'convert':
        return convert_zenodo(args.source, args.out)
    if args.cmd in ('fit','mark'):
        events, digest = load_events(args.events)
        if args.cmd == 'fit':
            excluded = exclusions(args.ledger, digest, events)
            data = train(events, args.cutoff, excluded, digest)
            save_json(args.out, data)
            return {k: data[k] for k in ('format','cutoff','training_events','exclusions','source_sha256')}
        ids = set(args.event_id)
        if ids - {e.event_id for e in events}:
            raise ValueError('unknown event_id')
        current = exclusions(args.previous, digest, events)
        updated = current - ids if args.restore else current | ids
        save_json(args.out, dict(format='shelf-corrections/1', source_sha256=digest,
                                 excluded=sorted(updated)))
        return {'excluded': len(updated), 'changed': len(current ^ updated)}
    shelf = Shelf.open(args.model)
    if args.cmd == 'recommend':
        return shelf.rank(args.reader, args.k)
    if args.cmd == 'related':
        return shelf.related(args.item, args.k)
    events, digest = load_events(args.events)
    if digest != shelf.data['source_sha256']:
        raise ValueError('evaluation file differs from training source')
    return evaluate(shelf, events, args.k, args.strata)


if __name__ == '__main__':
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        sys.exit(f'shelf: {error}')
