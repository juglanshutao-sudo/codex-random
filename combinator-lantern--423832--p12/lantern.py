"""Combinator Lantern — see and check SKI reductions."""
import argparse
import json
import sys
from pathlib import Path

from checker import verify
from lineage import Witness
from ski import parse, display, run


def unique_members(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'duplicate certificate member {key!r}')
        obj[key] = value
    return obj


def summary(proof):
    stop = proof['stop']
    kind = stop['kind']
    detail = {'step-limit':'more work remains; normalization undecided',
              'normal-form':'no reducible subtree',
              'cycle':f"identical to step {stop.get('back_to')}; this strategy repeats",
              'node-limit':f"next term requires {stop.get('required')} nodes"}
    return f"{kind} after {len(proof['moves'])} step(s) · {detail[kind]}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    for name, help_text in [('trace','show each selected redex'),('compare','run both strategies')]:
        p = sub.add_parser(name, help=help_text)
        p.add_argument('term', help='SKI expression; quote parentheses in your shell')
        p.add_argument('--watch', metavar='PATH', help='follow a chosen original tree node (root or L/R path)')
        p.add_argument('--steps', type=int, default=64)
        p.add_argument('--nodes', type=int, default=1023)
        if name == 'trace':
            p.add_argument('--strategy', choices=['normal','applicative'], default='normal')
            p.add_argument('--certificate', type=Path)
    p = sub.add_parser('check', help='verify a trace certificate independently')
    p.add_argument('file', type=Path)
    p.add_argument('--replay', action='store_true')
    p.add_argument('--watch', metavar='PATH', help='replay with descendants of this original node')
    p.add_argument('--expect', metavar='TERM', help='require this initial expression')
    a = parser.parse_args(argv)
    try:
        if a.cmd == 'check':
            with a.file.open('rb') as f:
                data = f.read(20_000_001)
            if len(data)>20_000_000:
                raise ValueError('certificate exceeds 20 MB')
            proof = json.loads(data, object_pairs_hook=unique_members)
            verify(proof)
            if a.expect is not None and parse(a.expect) != proof['initial']:
                raise ValueError('certificate starts from a different expression')
            witness = Witness(proof['initial'], a.watch) if a.watch is not None else None
            def replay(n, path, rule, code):
                print(f'{n:3d}  {rule} @ {path or "root"}   →  {display(code)}')
                if witness:
                    witness.advance(path, rule)
                    print('     '+witness.describe())
            if a.replay or witness:
                print(f"  0  start   {display(proof['initial'])}")
                if witness:
                    print(f"     {witness.describe()}   [{witness.original}]")
                verify(proof, replay)
            print('Verified', proof['strategy'], summary(proof))
            return 0
        term = parse(a.term)
        strategies = ['normal','applicative'] if a.cmd == 'compare' else [a.strategy]
        for strategy in strategies:
            witness = Witness(term, a.watch) if a.watch is not None else None
            print(f'{strategy}   {display(term)}')
            if witness:
                print(f'     {witness.describe()}   [{witness.original}]')
            def explain(n, path, rule, before, lo, hi, after):
                print(f'{n:3d}  {rule} @ {path or "root"}   [{display(before[lo:hi])}]   →  {display(after)}')
                if witness:
                    witness.advance(path, rule)
                    print('     '+witness.describe())
            proof = run(term,strategy,a.steps,a.nodes,explain)
            print(summary(proof))
            if getattr(a,'certificate',None):
                a.certificate.write_text(json.dumps(proof,indent=2)+'\n', encoding='utf-8')
                print('Saved', a.certificate)
        return 0
    except (ValueError, OSError, RecursionError) as e:
        print(f'lantern: {e}',file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
