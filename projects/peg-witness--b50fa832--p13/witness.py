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

from peg import Grammar, GrammarError, ResourceLimit, evaluate

KINDS = ('added', 'removed', 'tree')


def classify(old, new):
    if old['accepted'] != new['accepted']:
        return 'removed' if old['accepted'] else 'added'
    if old['accepted'] and old['tree'] != new['tree']:
        return 'tree'
    return None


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
    if not alphabet or len(set(alphabet)) != len(alphabet) or len(alphabet) > 64:
        raise ValueError('alphabet requires 1 to 64 distinct Unicode code points')
    if not 0 <= max_length <= 64 or not 1 <= budget <= 100_000:
        raise ValueError('length must be 0..64 and budget 1..100000')
    if seconds is not None and (not math.isfinite(seconds) or seconds < 0):
        raise ValueError('seconds must be a finite nonnegative number')
    alphabet = ''.join(sorted(alphabet))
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
                if (not isinstance(case, dict) or case.get('kind') not in KINDS
                        or not isinstance(case.get('input'), str)):
                    raise ValueError('invalid regression case')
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
            for label, grammar in zip(('old','new'), pair):
                trace = []
                side = evaluate(grammar, args.input, public, args.start, trace)
                print(f"{label}: {side['state']}   consumed {side['consumed']}")
                render_tree(side['tree'])
                if side['farthest_attempt']:
                    print('    Farthest attempted check:', side['farthest_attempt'])
                print('    Evaluation (memoized calls appear once per name and position):')
                for line in trace:
                    print('      ' + line)
            return 0
        outputs = [Path(p).resolve() for p in (args.json, args.cases) if p]
        if set(outputs) & {Path(p).resolve() for p in paths} or len(set(outputs)) != len(outputs):
            raise ValueError('output paths must differ from input grammars and each other')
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
