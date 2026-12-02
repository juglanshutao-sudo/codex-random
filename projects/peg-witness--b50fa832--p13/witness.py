#!/usr/bin/env python3
"""Compare, inspect, and replay two grammar revisions. No external packages."""
import argparse
import hashlib
from itertools import product
import json
import math
import os
from pathlib import Path
import signal
import sys
from tempfile import NamedTemporaryFile
from time import monotonic

from peg import Grammar, GrammarError, ResourceLimit, classify, evaluate
from cover import KINDS, make_cover, validate_domain


def load_pair(paths, requested, start):
    pair, ids = [], []
    for path in paths:
        raw = Path(path).read_bytes()
        try:
            grammar = Grammar(raw.decode('utf-8'))
        except (GrammarError, UnicodeError) as exc:
            raise ValueError(f'{path}: {exc}') from exc
        if start and start not in grammar.rules:
            raise ValueError(f'{path}: unknown start rule {start}')
        pair.append(grammar)
        ids.append({'file': Path(path).name, 'sha256': hashlib.sha256(raw).hexdigest(),
                    'start': start or grammar.start})
    names = set(pair[0].rules) | set(pair[1].rules)
    public = names if requested is None else set(requested)
    if public - names:
        raise ValueError('unknown public names: ' + ', '.join(sorted(public - names)))
    return pair, ids, public


def compare(pair, public, alphabet, max_length, budget, seconds=None, start=None,
            cancelled=lambda: False, clock=monotonic):
    alphabet = validate_domain(alphabet, max_length, budget)
    if seconds is not None and (not math.isfinite(seconds) or seconds < 0):
        raise ValueError('seconds must be a finite nonnegative number')
    deadline = None if seconds is None else clock() + seconds
    report = {'format': 'peg-witness/1', 'alphabet': alphabet, 'max_length': max_length,
              'budget': budget, 'seconds': seconds, 'public': sorted(public), 'checked': 0,
              'complete_through': -1, 'levels': [], 'stop': 'complete',
              'differences': dict.fromkeys(KINDS, 0), 'witnesses': {}}
    for length in range(max_length + 1):
        row = {'length': length, 'total': len(alphabet)**length, 'checked': 0}
        report['levels'].append(row)
        for pieces in product(alphabet, repeat=length):
            if cancelled():
                report['stop'] = 'cancelled'
                return report
            if report['checked'] >= budget:
                report['stop'] = 'budget'
                return report
            if deadline is not None and clock() >= deadline:
                report['stop'] = 'time'
                return report
            text = ''.join(pieces)
            try:
                old, new = [evaluate(g, text, public, start) for g in pair]
                kind = classify(old, new)
            except (ResourceLimit, RecursionError) as exc:
                report.update(stop='resource', stopped_at=text, detail=str(exc))
                return report
            shorter = report['checked'] - row['checked']
            if kind:
                report['differences'][kind] += 1
                if kind not in report['witnesses']:
                    report['witnesses'][kind] = {
                        'input': text, 'length': length, 'rank': report['checked'] + 1,
                        'all_shorter_checked': shorter, 'earlier_same_length_checked': row['checked'],
                        'old': old, 'new': new}
            row['checked'] += 1
            report['checked'] += 1
        report['complete_through'] = length
    return report


def encode(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + '\n'


def write_json(path, value):
    path = Path(path)
    with NamedTemporaryFile('w', dir=path.parent, prefix='.peg-witness-', encoding='utf-8', delete=False) as f:
        temporary = f.name
    try:
        Path(temporary).write_text(encode(value), encoding='utf-8')
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def compact(side):
    return {'accepted': side['accepted'], 'tree': side['tree'] if side['accepted'] else []}


def suite_from(report):
    cases = [{'kind': kind, 'input': w['input'], 'old': compact(w['old']), 'new': compact(w['new'])}
             for kind, w in sorted(report['witnesses'].items())]
    return {'format': 'peg-witness-cases/1', 'grammars': report['grammars'], 'public': report['public'],
            'start_override': report['start_override'], 'cases': cases}


def validate_case(case, public):
    if (not isinstance(case, dict) or case.get('kind') not in KINDS
            or not isinstance(case.get('input'), str)):
        raise ValueError('invalid regression case')

    def validate_tree(nodes, lo, hi):
        if not isinstance(nodes, list):
            raise ValueError('expected an ordered list of public nodes')
        for node in nodes:
            if (not isinstance(node, dict) or set(node) != {'name', 'span', 'children'}
                    or node['name'] not in public):
                raise ValueError('invalid public node in saved expectation')
            span = node['span']
            if (not isinstance(span, list) or len(span) != 2
                    or any(type(n) is not int for n in span) or not lo <= span[0] <= span[1] <= hi):
                raise ValueError('invalid code-point span in saved expectation')
            validate_tree(node['children'], *span)
            lo = span[1]

    for label in ('old', 'new'):
        side = case.get(label)
        if (not isinstance(side, dict) or set(side) != {'accepted', 'tree'}
                or type(side['accepted']) is not bool or (not side['accepted'] and side['tree'] != [])):
            raise ValueError(f'invalid {label} saved expectation')
        validate_tree(side['tree'], 0, len(case['input']))
    if classify(case['old'], case['new']) != case['kind']:
        raise ValueError('saved case kind disagrees with its expectations')


def render_tree(tree, indent='    '):
    for node in tree:
        a, b = node['span']
        print(f"{indent}{node['name']} [{a},{b})")
        render_tree(node['children'], indent + '  ')


def summary(report):
    print(f"Checked {report['checked']} candidates on {json.dumps(report['alphabet'],ensure_ascii=False)} "
          f"through requested length {report['max_length']}.")
    end = report['complete_through']
    print(f"Fully checked lengths: {'none' if end < 0 else '0..' + str(end)}. Stop: {report['stop']}.")
    if report['stop'] != 'complete':
        level = report['levels'][-1]
        print(f"Length {level['length']}: {level['checked']}/{level['total']} checked.")
    if report.get('detail'):
        print(f"Candidate {report['stopped_at']!r}: {report['detail']}")
    for kind in KINDS:
        w = report['witnesses'].get(kind)
        if w:
            print(f"{kind:7} {report['differences'][kind]:6}   shortest {w['input']!r}   "
                  f"({w['all_shorter_checked']} shorter checked, "
                  f"{w['earlier_same_length_checked']} earlier at this length)")
        else:
            print(f"{kind:7}      0   no witness in checked candidates")


def first_tree_change(left, right, parent='public roots'):
    for index in range(max(len(left), len(right))):
        old = left[index] if index < len(left) else None
        new = right[index] if index < len(right) else None
        path = f'{parent}[{index}]'

        def label(node):
            if node is None:
                return '(no node)'
            lo, hi = node['span']
            return f"{node['name']} [{lo},{hi})"

        if label(old) != label(new):
            return f'First differing public node at {path}: {label(old)} → {label(new)}'
        change = first_tree_change(old['children'], new['children'], f"{path}/{old['name']}")
        if change:
            return change
    return None


def sources(ids):
    return [{key: row[key] for key in ('sha256', 'start')} for row in ids]


def verify_cover(paths, filename, expand):
    saved = json.loads(Path(filename).read_text(encoding='utf-8'))
    if not isinstance(saved, dict) or saved.get('format') != 'peg-witness-cover/1':
        raise ValueError('unknown finite-cover format')
    public, start = saved['public'], saved['start_override']
    if not isinstance(public, list) or not all(isinstance(name, str) for name in public):
        raise ValueError('invalid public names in cover')
    if start is not None and (not isinstance(start, str) or not start):
        raise ValueError('invalid start override in cover')
    pair, ids, public = load_pair(paths, public, start)
    if saved.get('grammars') != sources(ids):
        print('FAIL grammar digest or start rule differs from certificate')
        return 1
    alphabet, bound = saved['alphabet'], saved['max_length']
    alphabet = validate_domain(alphabet, bound, 100000)
    concrete = sum(len(alphabet)**n for n in range(bound + 1))
    if expand and concrete > 100000:
        raise ValueError(f'--expand requires {concrete} inputs, limit is 100000')
    fresh = make_cover(pair, public, alphabet, bound, 100000, start)
    fresh['grammars'] = sources(ids)
    # JSON spelling distinguishes true from 1 and 1 from 1.0 in stored counts/spans.
    for key in sorted(set(fresh) | set(saved)):
        if (key not in fresh or key not in saved
                or json.dumps(saved[key], sort_keys=True) != json.dumps(fresh[key], sort_keys=True)):
            print(f'FAIL certificate field {key} disagrees with recomputation')
            return 1
    if expand:
        raw = compare(pair, public, alphabet, bound, 100000, start=start)
        if raw['stop'] != 'complete':
            raise ValueError(f"exhaustive check stopped: {raw['stop']}")
        if (raw['checked'] != fresh['concrete_inputs'] or raw['differences'] != fresh['differences']
                or raw['witnesses'] != fresh['witnesses']):
            print('FAIL ordinary enumeration disagrees on coverage, counts or shortest witnesses')
            return 1
        print(f'Expanded all {concrete} concrete inputs and matched counts and shortest witnesses.')
    print(f"Verified {fresh['representatives_checked']} representatives covering {concrete} concrete inputs.")
    return 0


def bind_pair(parser):
    parser.add_argument('old', help='old UTF-8 grammar file')
    parser.add_argument('new', help='new UTF-8 grammar file')


def bind_projection(parser):
    parser.add_argument('--public', help='comma-separated visible names; empty means recognition only')
    parser.add_argument('--start', help='common start name; default is first rule in each grammar')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    search = commands.add_parser('compare', help='search short inputs for differences')
    bind_pair(search)
    bind_projection(search)
    search.add_argument('--alphabet', required=True, help='distinct literal code points; sorted for enumeration')
    search.add_argument('--max-length', required=True, type=int)
    search.add_argument('--budget', type=int, default=100000)
    search.add_argument('--seconds', type=float, help='soft time limit checked between candidates')
    search.add_argument('--json', metavar='PATH', help='write full report')
    search.add_argument('--cases', metavar='PATH', help='write replayable regression cases')
    cover = commands.add_parser('cover', help='certify a full finite domain using character classes')
    bind_pair(cover)
    bind_projection(cover)
    cover.add_argument('--alphabet', required=True)
    cover.add_argument('--max-length', required=True, type=int)
    cover.add_argument('--budget', type=int, default=100000, help='maximum representative words')
    cover.add_argument('--json', metavar='PATH', required=True, help='write the finite-cover certificate')
    verify = commands.add_parser('verify-cover', help='recompute a finite-cover certificate from both grammars')
    bind_pair(verify)
    verify.add_argument('certificate')
    verify.add_argument('--expand', action='store_true', help='also enumerate every concrete input (up to 100000)')
    inspect = commands.add_parser('inspect', help='trace both grammar runs on one supplied input')
    bind_pair(inspect)
    bind_projection(inspect)
    inspect.add_argument('input')
    replay = commands.add_parser('replay', help='compare current parsers with saved expectations')
    bind_pair(replay)
    replay.add_argument('cases', help='exported regression suite')
    args = parser.parse_args(argv)
    try:
        paths = [args.old, args.new]
        if args.command == 'verify-cover':
            return verify_cover(paths, args.certificate, args.expand)
        if args.command == 'replay':
            suite = json.loads(Path(args.cases).read_text(encoding='utf-8'))
            if not isinstance(suite, dict) or suite.get('format') != 'peg-witness-cases/1':
                raise ValueError('unknown regression suite format')
            if not isinstance(suite.get('public'), list) or not all(isinstance(n,str) for n in suite['public']):
                raise ValueError('suite requires a list of public rule names')
            if not isinstance(suite.get('cases'), list):
                raise ValueError('suite requires a list of cases')
            start = suite['start_override']
            if start is not None and not isinstance(start, str):
                raise ValueError('suite start_override must be a name or null')
            pair, _, public = load_pair(paths, suite['public'], start)
            failures = 0
            for case in suite['cases']:
                validate_case(case, public)
                for label, grammar in zip(('old','new'), pair):
                    actual = compact(evaluate(grammar, case['input'], public, start))
                    if actual != case[label]:
                        print(f"FAIL {label} {case['input']!r}\n  expected {case[label]!r}\n  got {actual!r}")
                        failures += 1
            print(f"Replayed {len(suite['cases'])} inputs on both revisions; {failures} expectation mismatches.")
            return int(failures > 0)
        names = None if args.public is None else [n.strip() for n in args.public.split(',') if n.strip()]
        pair, ids, public = load_pair(paths, names, args.start)
        if args.command == 'inspect':
            sides = []
            for label, grammar in zip(('old','new'), pair):
                trace = []
                side = evaluate(grammar, args.input, public, args.start, trace)
                print(f"{label}: {side['state']}   consumed {side['consumed']}")
                sides.append(side)
                render_tree(side['tree'])
                if side['farthest_attempt']:
                    print('    Farthest attempted check:', side['farthest_attempt'])
                print('    Evaluation (memoized calls appear once per name, position and capture mode):')
                for line in trace:
                    print('      ' + line)
            kind = classify(*sides)
            print('Projected result:', kind or 'unchanged')
            if kind == 'tree':
                print(first_tree_change(sides[0]['tree'], sides[1]['tree']))
            return 0
        outputs = [Path(p).resolve() for p in (args.json, getattr(args, 'cases', None)) if p]
        if set(outputs) & {Path(p).resolve() for p in paths} or len(set(outputs)) != len(outputs):
            raise ValueError('output paths must differ from input grammars and each other')
        if args.command == 'cover':
            report = make_cover(pair, public, args.alphabet, args.max_length, args.budget, args.start)
            report['grammars'] = sources(ids)
            write_json(args.json, report)
            print(f"Covered {report['concrete_inputs']} concrete inputs through length {args.max_length} "
                  f"with {report['representatives_checked']} representatives in {len(report['classes'])} classes.")
            for kind, count in report['differences'].items():
                w = report['witnesses'].get(kind)
                detail = f"shortest {w['input']!r}, concrete rank {w['rank']}" if w else 'no witness'
                print(f'{kind:7} {count:12}   {detail}')
            return 0
        interrupted = False

        def stop(signum, frame):
            nonlocal interrupted
            interrupted = True
        previous = signal.signal(signal.SIGINT, stop)
        try:
            report = compare(pair, public, args.alphabet, args.max_length, args.budget,
                             args.seconds, args.start, lambda: interrupted)
        finally:
            signal.signal(signal.SIGINT, previous)
        report.update(grammars=ids, start_override=args.start)
        if args.json:
            write_json(args.json, report)
        if args.cases:
            write_json(args.cases, suite_from(report))
        summary(report)
        return 0 if report['stop'] == 'complete' else 3
    except (ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    sys.exit(main())
