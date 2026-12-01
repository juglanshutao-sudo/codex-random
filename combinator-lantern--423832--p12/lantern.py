"""Combinator Lantern — see and check SKI reductions."""
import argparse
import json
import sys
from pathlib import Path

from checker import verify
from ski import parse, display, run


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
        p.add_argument('--steps', type=int, default=64)
        p.add_argument('--nodes', type=int, default=1023)
        if name == 'trace':
            p.add_argument('--strategy', choices=['normal','applicative'], default='normal')
            p.add_argument('--certificate', type=Path)
    p = sub.add_parser('check', help='verify a trace certificate independently')
    p.add_argument('file', type=Path)
    p.add_argument('--replay', action='store_true')
    a = parser.parse_args(argv)
    try:
        if a.cmd == 'check':
            with a.file.open('rb') as f:
                data = f.read(20_000_001)
            if len(data)>20_000_000:
                raise ValueError('certificate exceeds 20 MB')
            proof = json.loads(data)
            def replay(n, path, rule, code):
                print(f'{n:3d}  {rule} @ {path or "root"}   →  {display(code)}')
            verify(proof, replay if a.replay else None)
            print('Verified', proof['strategy'], summary(proof))
            return 0
        term = parse(a.term)
        strategies = ['normal','applicative'] if a.cmd == 'compare' else [a.strategy]
        for strategy in strategies:
            print(f'{strategy}   {display(term)}')
            def explain(n, path, rule, before, lo, hi, after):
                print(f'{n:3d}  {rule} @ {path or "root"}   [{display(before[lo:hi])}]   →  {display(after)}')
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
