#!/usr/bin/env python3
"""Explain Debian binary package candidate selection for explicit source priorities."""
import argparse
import gzip
import json
import lzma
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, replace
from functools import cmp_to_key, lru_cache
from pathlib import Path


class InputError(ValueError):
    pass


@lru_cache(maxsize=8192)
def parts(version):
    tail = version
    epoch = 0
    if ':' in tail:
        raw, tail = tail.split(':', 1)
        if not re.fullmatch(r'[0-9]+', raw):
            raise InputError(f'invalid epoch in {version!r}')
        digits = raw.lstrip('0') or '0'
        if (len(digits), digits) > (10, '2147483647'):
            raise InputError(f'epoch out of range in {version!r}')
        epoch = int(digits)
    upstream, sep, revision = tail.rpartition('-')
    if not sep:
        upstream, revision = tail, '0'
    if not re.fullmatch(r'[0-9][a-zA-Z0-9.+:~-]*', upstream) or not re.fullmatch(r'[a-zA-Z0-9.+~]+', revision):
        raise InputError(f'invalid Debian version {version!r}')
    return epoch, upstream, revision


def cmp(a, b):
    return (a > b) - (a < b)


def order(c):
    if c == '~':
        return -1
    if not c or c.isdigit():
        return 0
    return ord(c) if c.isalpha() else ord(c) + 256


def component(a, b):
    i = j = 0
    while i < len(a) or j < len(b):
        while (i < len(a) and not a[i].isdigit()) or (j < len(b) and not b[j].isdigit()):
            x = order(a[i:i+1])
            y = order(b[j:j+1])
            if x != y:
                return cmp(x, y)
            i += 1
            j += 1
        while i < len(a) and a[i] == '0':
            i += 1
        while j < len(b) and b[j] == '0':
            j += 1
        m, n = i, j
        while i < len(a) and a[i].isdigit():
            i += 1
        while j < len(b) and b[j].isdigit():
            j += 1
        c = cmp(i-m, j-n) or cmp(a[m:i], b[n:j])
        if c:
            return c
    return 0


def compare(a, b):
    ae, au, ar = parts(a)
    be, bu, br = parts(b)
    return cmp(ae, be) or component(au, bu) or component(ar, br)


def paragraphs(path):
    opener = {'.gz': gzip.open, '.xz': lzma.open}.get(Path(path).suffix, open)
    fields = {}
    key = None
    start = 1
    with opener(path, 'rt', encoding='utf-8') as src:
        for line_no, raw in enumerate(src, 1):
            line = raw.rstrip('\r\n')
            if not line:
                if fields:
                    yield start, fields
                fields, key = {}, None
            elif line[0] in ' \t':
                if key is None:
                    raise InputError(f'{path}:{line_no}: orphan continuation')
                fields[key] += '\n' + line
            else:
                name, colon, value = line.partition(':')
                if not colon or not re.fullmatch('[!-9;-~]+', name) or name[0] in '#-':
                    raise InputError(f'{path}:{line_no}: invalid field name')
                key = name.lower()
                if key in fields:
                    raise InputError(f'{path}:{line_no}: duplicate field {name}')
                if not fields:
                    start = line_no
                fields[key] = value.strip(' \t')
    if fields:
        yield start, fields


@dataclass(frozen=True)
class Offer:
    version: str
    priority: int
    source: str
    line: int


def fully_installed(raw):
    words = raw.lower().split()
    if len(words) != 3:
        raise InputError('Status must contain selection, error flag, and lifecycle')
    selection, flag, state = words
    if selection not in {'unknown', 'install', 'hold', 'deinstall', 'purge'}:
        raise InputError(f'invalid Status selection {selection!r}')
    if flag not in {'ok', 'reinstreq'}:
        raise InputError(f'invalid Status error flag {flag!r}')
    if state not in {'not-installed', 'config-files', 'half-installed', 'unpacked',
                     'half-configured', 'triggers-awaited', 'triggers-pending', 'installed'}:
        raise InputError(f'invalid Status lifecycle {state!r}')
    return state == 'installed'


def read_index(path, source, priority, inventory, installed=None):
    for line, stanza in paragraphs(path):
        try:
            name = stanza['package']
            if not re.fullmatch(r'[a-z0-9][a-z0-9+.-]+', name):
                raise InputError('invalid package name')
            if installed is not None and not fully_installed(stanza['status']):
                continue
            arch = stanza['architecture']
            if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', arch):
                raise InputError('invalid architecture')
            version = stanza['version']
            parts(version)
            key = (name, arch)
            if installed is not None:
                if key in installed:
                    raise InputError('duplicate installed identity')
                installed[key] = version
            inventory[key].append(Offer(version, priority, source, line))
        except (KeyError, InputError) as e:
            raise InputError(f'{path}:{line}: {e}') from e


def trace(offers, current):
    def rank(a, b):
        return (cmp(b.priority, a.priority) or compare(b.version, a.version)
                or cmp(a.source, b.source) or cmp(a.version, b.version) or cmp(a.line, b.line))
    best = None
    rows = []
    for offer in sorted(offers, key=cmp_to_key(rank)):
        delta = compare(offer.version, current) if current is not None else None
        if offer.priority <= 0:
            reason = 'nonpositive-priority'
        elif delta == -1 and offer.priority < 1000:
            reason = 'downgrade-needs-1000'
        elif best is None:
            best, reason = offer, 'selected'
        elif best.priority != offer.priority:
            reason = 'lower-priority'
        elif compare(best.version, offer.version):
            reason = 'older-at-equal-priority'
        else:
            reason = 'equivalent-offer'
        rows.append(dict(vars(offer), relative_to_installed=delta, reason=reason))
    if best is None:
        action = 'unavailable'
    elif current is None:
        action = 'new'
    else:
        action = {-1: 'downgrade', 0: 'retain', 1: 'upgrade'}[compare(best.version, current)]
    return dict(installed=current, action=action, candidate=best.version if best else None, offers=rows)


def priority_sweep(offers, current, label):
    """Partition the signed priority range at every possible change of winner."""
    fixed = [offer for offer in offers if offer.source != label]
    selected_fixed = next((r for r in trace(fixed, current)['offers'] if r['reason'] == 'selected'), None)
    # Archive eligibility changes at 1 and 1000. Within those bands the
    # archive winner is fixed, and can overtake the fixed winner only at
    # its priority (version tie break) or one integer above it.
    cuts = {-32768, 1, 1000, 32768}
    if selected_fixed:
        fixed_priority = selected_fixed['priority']
        cuts.update((fixed_priority, fixed_priority + 1))
    boundaries = sorted(cuts)
    intervals = []
    for low, stop in zip(boundaries, boundaries[1:]):
        trial = [replace(o, priority=low) if o.source == label else o for o in offers]
        result = trace(trial, current)
        winner = next((r for r in result['offers'] if r['reason'] == 'selected'), {})
        outcome = dict(candidate=result['candidate'], action=result['action'],
                       source=winner.get('source'), line=winner.get('line'))
        if intervals and intervals[-1]['outcome'] == outcome:
            intervals[-1]['max'] = stop - 1
        else:
            intervals.append(dict(min=low, max=stop - 1, outcome=outcome))
    return intervals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--status', required=True, help='installed dpkg status snapshot')
    parser.add_argument('--source', nargs=3, metavar=('LABEL', 'PRIORITY', 'PACKAGES'), action='append', default=[])
    parser.add_argument('--json', action='store_true', help='print the full decision trace as JSON')
    parser.add_argument('--explain', action='store_true', help='include each candidate reason in the text output')
    parser.add_argument('--fail-downgrade', action='store_true', help='exit 1 if any selected candidate is older')
    parser.add_argument('--sweep', metavar='LABEL', help='find priority ranges that change the winning offer from a source')
    args = parser.parse_args()
    installed = {}
    inventory = defaultdict(list)
    try:
        read_index(args.status, '@installed', 100, inventory, installed)
        labels = {'@installed'}
        for label, priority, path in args.source:
            if label in labels or not re.fullmatch(r'[A-Za-z0-9_.-]+', label):
                raise InputError(f'invalid or duplicate source label {label!r}')
            labels.add(label)
            if not re.fullmatch(r'-?[0-9]{1,5}', priority) or not -32768 <= int(priority) <= 32767:
                raise InputError(f'priority outside signed 16-bit range: {priority!r}')
            read_index(path, label, int(priority), inventory)
        if args.sweep is not None and (args.sweep not in labels or args.sweep == '@installed'):
            raise InputError(f'unknown archive for --sweep: {args.sweep!r}')
    except (OSError, EOFError, ValueError, lzma.LZMAError) as e:
        parser.exit(2, f'epoch-ladder: {e}\n')
    rows = [dict(package=key[0], architecture=key[1], **trace(offers, installed.get(key)))
            for key, offers in sorted(inventory.items())]
    if args.sweep:
        for row in rows:
            key = (row['package'], row['architecture'])
            if any(o.source == args.sweep for o in inventory[key]):
                row['priority_ranges'] = priority_sweep(inventory[key], installed.get(key), args.sweep)
    counts = {action: sum(r['action'] == action for r in rows)
              for action in ('new', 'retain', 'upgrade', 'downgrade', 'unavailable')}
    if args.json:
        report = dict(schema=1, counts=counts, packages=rows)
        if args.sweep:
            report['sweep_source'] = args.sweep
        print(json.dumps(report, indent=2))
    else:
        for r in rows:
            print(f"{r['package']}:{r['architecture']}  {r['action']:11} {r['installed'] or '—'} → {r['candidate'] or '—'}")
            if args.explain:
                for offer in r['offers']:
                    print(f"  {offer['source']}:{offer['line']}  {offer['version']}  pin={offer['priority']}  {offer['reason']}")
            for band in r.get('priority_ranges', []):
                outcome = band['outcome']
                print(f"  {args.sweep} pin {band['min']}..{band['max']}: {outcome['action']} "
                      f"{outcome['candidate'] or '—'} ({outcome['source'] or 'no source'})")
        print('  '.join(f'{k}={v}' for k, v in counts.items()))
    return int(args.fail_downgrade and counts['downgrade'] > 0)


if __name__ == '__main__':
    sys.exit(main())
