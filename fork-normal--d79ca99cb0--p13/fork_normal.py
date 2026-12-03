#!/usr/bin/env python3
"""Inspect finite, unconditional first-order term rewrite systems."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from terms import overlaps, read_rules
from proof import FORMAT, replay, rules_digest, verdict


def analyze(rules, depth, states):
    from search import bounded_search
    entries = []
    for desc, _, left, right in overlaps(rules):
        result = bounded_search(rules, left, right, depth, states)
        entries.append(dict(overlap=desc, result=result))
    return dict(format=FORMAT, rules_sha256=rules_digest(rules),
                bounds=dict(depth=depth, states=states), forks=entries, verdict=verdict(entries))


def location(pos):
    return '.'.join(map(str, pos)) or 'root'


def summary(cert):
    print(f"{cert['verdict']} | {len(cert['forks'])} critical peaks | "
          f"depth {cert['bounds']['depth']}, states/side {cert['bounds']['states']}")
    for i, entry in enumerate(cert['forks'], 1):
        d, r = entry['overlap'], entry['result']
        print(f"\n[{i}] {d['outer']} / {d['inner']} @ {location(d['position'])}  {r['status']}")
        print(f"    peak  {d['peak']}")
        if d['mgu']:
            print('    mgu   ' + ', '.join(f'{v} = {t}' for v, t in d['mgu'].items()))
        for j, key in enumerate(('left', 'right')):
            print(f"    {key:5} {d[key]}")
            if 'paths' in r:
                for step in r['paths'][j]:
                    print(f"          --{step['rule']}@{location(step['position'])}--> {step['result']}")
            elif 'sets' in r:
                nodes = r['sets'][j]
                print(f"          closed set ({len(nodes)}): {', '.join(n['term'] for n in nodes)}")
            else:
                obs = r['observations'][j]
                reason = ', '.join(obs['limits']) or 'frontier exhausted'
                print(f"          visited {obs['visited']} ({reason})")


def save_proof(path, cert, rule_path):
    if (path.resolve() == rule_path.resolve() or
            (path.exists() and os.path.samefile(path, rule_path))):
        raise ValueError('proof path collides with rule input')
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, encoding='utf-8',
                                         delete=False) as out:
            name = out.name
            json.dump(cert, out, indent=2)
            out.write('\n')
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def unique_members(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'duplicate JSON key: {key!r}')
        obj[key] = value
    return obj


def invalid_constant(token):
    raise ValueError(f'invalid JSON number: {token}')


def main(argv=None):
    p = argparse.ArgumentParser(description='Fork Normal · 一阶项重写临界峰分析')
    subs = p.add_subparsers(dest='command', required=True)
    a = subs.add_parser('analyze', help='枚举临界对，搜索共同后继和反例')
    a.add_argument('rules', type=Path)
    a.add_argument('--depth', type=int, default=5, help='每边最大步数（默认 5）')
    a.add_argument('--states', type=int, default=256, help='每边最多保存的不同项，含起点（默认 256）')
    a.add_argument('--proof', type=Path, help='原子写入 JSON 证据')
    v = subs.add_parser('verify', help='按原规则复核重叠覆盖及每一步证据')
    v.add_argument('rules', type=Path)
    v.add_argument('proof', type=Path)
    args = p.parse_args(argv)
    try:
        rules = read_rules(args.rules.read_text(encoding='utf-8'))
        if args.command == 'verify':
            cert = json.loads(args.proof.read_text(encoding='utf-8'),
                              object_pairs_hook=unique_members, parse_constant=invalid_constant)
            result = replay(rules, cert)
            unknown = sum(e['result']['status'] == 'unknown' for e in cert['forks'])
            print(f"verified {len(cert['forks'])} peaks | {result} | {unknown} unknown (peak only)")
        else:
            if args.depth < 0 or args.states < 1:
                raise ValueError('depth must be >= 0 and states >= 1')
            cert = analyze(rules, args.depth, args.states)
            if args.proof:
                save_proof(args.proof, cert, args.rules)
            summary(cert)
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as e:
        print(f'error: {e}', file=sys.stderr)
        return 2

if __name__ == '__main__':
    sys.exit(main())
