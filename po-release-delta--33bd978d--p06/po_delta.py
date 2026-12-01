#!/usr/bin/env python3
"""Compare release-to-release gettext coverage and argument contracts."""
import argparse
from collections import Counter
import json
import sys
from dataclasses import asdict, dataclass

from po_catalog import load
from printf_contract import InvalidBinding, bindings


@dataclass(frozen=True, order=True)
class Finding:
    code: str
    slot: int = -1
    argument: int = -1
    detail: str = ''


def inspect(entry, count, template=None, prior=None):
    findings = set()
    if 'fuzzy' in entry.flags:
        findings.add(Finding('fuzzy'))
    expected = set(range(count)) if entry.plural is not None else {0}
    for slot in sorted(expected):
        if not entry.forms.get(slot):
            findings.add(Finding('empty-form', slot))
    for slot in entry.forms.keys() - expected:
        findings.add(Finding('unexpected-form', slot))
    metadata = next((item for item in (template, entry, prior)
                     if item and item.flags & {'c-format', 'no-c-format'}), entry)
    if 'c-format' not in metadata.flags or 'no-c-format' in metadata.flags:
        return findings
    try:
        source = template or entry
        contracts = [bindings(source.source)]
        if source.plural is not None:
            contracts.append(bindings(source.plural))
    except ValueError as exc:
        findings.add(Finding('format-review', detail=str(exc)))
        return findings
    for slot, translation in entry.forms.items():
        if not translation:
            continue
        try:
            actual = bindings(translation)
        except ValueError as exc:
            code = 'format-invalid' if isinstance(exc, InvalidBinding) else 'format-review'
            findings.add(Finding(code, slot, detail=str(exc)))
            continue
        # Where the two source signatures differ, only diagnose a binding
        # incompatible with every source. The language determines slot meaning.
        for arg in sorted(set(actual).union(*(s.keys() for s in contracts))):
            choices = {s.get(arg) for s in contracts}
            if actual.get(arg) in choices:
                continue
            wanted = ' or '.join(sorted(x or 'absent' for x in choices))
            found = actual.get(arg, 'absent')
            code = 'format-argument'
            if (found == 'absent' and entry.plural is not None
                    and all(t and t.endswith((':signed', ':unsigned')) for t in choices)):
                # A language can encode a singleton count directly in its words.
                code = 'omitted-plural-argument'
            findings.add(Finding(code, slot, arg, f'{wanted} → {found}'))
    return findings


def summary(catalog, issues):
    translated = sum(not any(i.code in {'empty-form','fuzzy','unexpected-form'} for i in findings)
                     for findings in issues.values())
    flags = Counter(flag for entry in catalog.entries.values() for flag in entry.flags
                    if flag.endswith('-format') and flag != 'c-format')
    return dict(language=catalog.language, keys=len(catalog.entries), translated=translated,
                nplurals=catalog.plural_count, plural_expression=catalog.plural_expression,
                other_format_flags=dict(sorted(flags.items())))


def location(entry):
    return {'line': entry.line, 'references': list(entry.references)} if entry else None


def compare(before, after, target=None, fail_removed=False, fail_reviews=False):
    if before.language and after.language and before.language != after.language:
        raise ValueError(f'catalog languages differ: {before.language!r} and {after.language!r}')
    targets = target.entries if target else {}
    old = {k: inspect(e, before.plural_count, targets.get(k)) for k, e in before.entries.items()}
    new = {k: inspect(e, after.plural_count, targets.get(k), before.entries.get(k))
           for k, e in after.entries.items()}
    keys = old.keys() | new.keys() | (target.entries.keys() if target else set())
    rows = []
    counts = dict.fromkeys(('added','removed','introduced','fixed','inherited','blocking'), 0)

    def record(key, state, finding=None, blocks=False):
        counts[state] += 1
        counts['blocking'] += int(blocks)
        rows.append(dict(state=state, context=key[0], msgid=key[1],
                         issue=asdict(finding) if finding else None, blocking=blocks,
                         baseline=location(before.entries.get(key)),
                         candidate=location(after.entries.get(key)),
                         template=location(target.entries.get(key)) if target else None))

    for key in sorted(keys, key=lambda k: (k[1], k[0] is not None, k[0] or '')):
        prev, curr = before.entries.get(key), after.entries.get(key)
        required = target and key in target.entries
        if not prev and curr:
            record(key, 'added')
        if prev and not curr:
            record(key, 'removed', blocks=fail_removed and not required)
        if not curr:
            if required:
                record(key, 'introduced' if prev else 'inherited', Finding('required-key-missing'), bool(prev))
            continue
        left, right = set(old.get(key, set())), set(new[key])
        if prev and 'c-format' in prev.flags and 'c-format' not in curr.flags:
            right.add(Finding('format-flag-removed'))
        if required:
            source = target.entries[key]
            for message, bag in ((curr, right), (prev, left)):
                if message and message.plural != source.plural:
                    bag.add(Finding('template-plural-drift'))
                if message and 'c-format' in source.flags and 'c-format' not in message.flags:
                    bag.add(Finding('template-format-flag-missing'))
        for state, differences in [('introduced', right-left), ('fixed', left-right), ('inherited', left & right)]:
            for finding in sorted(differences):
                advisory = finding.code in {'omitted-plural-argument','format-review','format-flag-removed'}
                record(key, state, finding, state == 'introduced' and (not advisory or fail_reviews))
    notices = []
    if not before.language or not after.language:
        notices.append('A Language header is missing. Verify the files belong to the same locale.')
    if (before.plural_count, before.plural_expression) != (after.plural_count, after.plural_expression):
        notices.append('Plural-Forms changed. Review the meaning of target slot numbers.')
    return dict(schema_version=1, baseline=summary(before, old), candidate=summary(after, new),
                counts=counts, notices=notices, events=rows)


def render(report, all_events=False):
    print('PO release delta')
    for label in ('baseline','candidate'):
        row = report[label]
        print(f'  {label:<9} {row["translated"]}/{row["keys"]} translated   {row["language"] or "unspecified locale"}')
    print('  ' + '   '.join(f'{n} {name}' for name,n in report['counts'].items()))
    for note in report['notices']:
        print(f'  NOTE {note}')
    for event in report['events']:
        if event['state'] == 'inherited' and not all_events:
            continue
        issue = event['issue']
        what = issue['code'] if issue else 'key'
        if issue and issue['slot'] >= 0:
            what += f' [form {issue["slot"]}]'
        if issue and issue['argument'] >= 0:
            what += f' [arg {issue["argument"]}]'
        if issue and issue['detail']:
            what += ' ' + issue['detail']
        where = ' → '.join(str(event[label]['line']) if event[label] else '∅'
                           for label in ('baseline','candidate'))
        context = '' if event['context'] is None else f' ({event["context"]!r})'
        print(f'  {"!" if event["blocking"] else " "} {event["state"]:<10} {event["msgid"]!r}{context} · {what} · lines {where}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', help='previous release PO')
    parser.add_argument('candidate', help='candidate release PO for the same domain and locale')
    parser.add_argument('--template', metavar='CURRENT.pot', help='verify keys required by the current source template')
    parser.add_argument('--fail-on-removal', action='store_true', help='also block on unconfirmed retired keys')
    parser.add_argument('--fail-on-review', action='store_true', help='block on introduced manual-review findings as well')
    parser.add_argument('--json', action='store_true', help='write the complete machine-readable ledger to stdout')
    parser.add_argument('--all', action='store_true', help='include inherited findings in text output')
    args = parser.parse_args(argv)
    try:
        report = compare(load(args.baseline), load(args.candidate),
                         load(args.template, template=True) if args.template else None,
                         args.fail_on_removal, args.fail_on_review)
    except (ValueError, OSError) as exc:
        print(f'po-release-delta: {exc}', file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        render(report, args.all)
    return int(report['counts']['blocking'] > 0)


if __name__ == '__main__':
    sys.exit(main())
