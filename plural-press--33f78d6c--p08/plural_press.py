#!/usr/bin/env python3
"""Plural Press — inspect printf argument contracts in gettext PO translations."""
import argparse
from collections import Counter
import gettext
import json
from pathlib import Path
import re
import sys

from po_reader import POError, read_catalog
from signatures import FormatError, signature


def plural_header(entries):
    for entry in entries:
        fields = entry.fields
        if 'msgctxt' in fields or fields['msgid'].value or 'msgstr' not in fields:
            continue
        header = fields['msgstr']
        charset = re.search(r'^Content-Type:[^\n]*?charset=([^\s;]+)', header.value, re.I | re.M)
        if charset and charset[1].lower() not in ('utf-8', 'utf8', 'us-ascii'):
            raise POError(header.line, 'catalog declares an unsupported charset: ' + charset[1])
        forms = re.search(r'^Plural-Forms:\s*([^\n]+)', header.value, re.I | re.M)
        if not forms:
            break
        count = re.search(r'\bnplurals\s*=\s*(\d+)\s*;', forms[1])
        expr = re.search(r'\bplural\s*=\s*([^;]+)', forms[1])
        if not count or not expr or len(count[1]) > 3 or int(count[1]) < 1:
            raise POError(header.line, 'invalid or unsupported Plural-Forms header')
        try:
            one = gettext.c2py(expr[1])(1)
        except (ValueError, ArithmeticError, RecursionError) as err:
            raise POError(header.line, f'invalid Plural-Forms expression: {err}') from err
        if not 0 <= one < int(count[1]):
            raise POError(header.line, 'plural(1) is outside the declared forms')
        # These two rules prove that the form chosen at n=1 is a singleton.
        # Evaluating a rule only at 1 cannot prove this for other languages.
        compact = re.sub(r'[\s()]', '', expr[1])
        singleton = int(count[1]) == 2 and compact in ('n!=1', 'n==1', '1!=n', '1==n')
        return int(count[1]), one if singleton else None
    return None, None


def lint(text, include_fuzzy=False, keep_singular_arguments=False):
    entries, obsolete = read_catalog(text)
    nplurals, one = plural_header(entries)
    stats = Counter(entries=0, checked=0, translations=0, empty=0, fuzzy=0, unflagged=0, obsolete=obsolete)
    problems = []
    for entry in entries:
        fields = entry.fields
        if not fields['msgid'].value and 'msgctxt' not in fields:
            continue
        stats['entries'] += 1
        if 'c-format' not in entry.flags or 'no-c-format' in entry.flags:
            stats['unflagged'] += 1
            continue
        if 'fuzzy' in entry.flags and not include_fuzzy:
            stats['fuzzy'] += 1
            continue
        stats['checked'] += 1
        def report(code, key, line, message, **details):
            problems.append(dict(code=code, field=key, line=line, message=message,
                                 msgid=fields['msgid'].value,
                                 context=fields['msgctxt'].value if 'msgctxt' in fields else None,
                                 references=entry.refs, **details))
        def parse(key):
            field = fields[key]
            try:
                return signature(field.value)
            except FormatError as err:
                report('format', key, field.locate(err.offset), str(err))
                return None
        sources = {key: parse(key) for key in ('msgid', 'msgid_plural') if key in fields}
        plural = 'msgid_plural' in sources
        base = 'msgid_plural' if plural else 'msgid'
        translations = [key for key in fields if key.startswith('msgstr')]
        if plural and nplurals is not None and len(translations) != nplurals:
            report('forms', 'msgid_plural', fields['msgid_plural'].line,
                   f'header declares {nplurals} forms, entry contains {len(translations)}')
        for key in translations:
            if not fields[key].value:
                stats['empty'] += 1
                continue
            stats['translations'] += 1
            actual = parse(key)
            expected = sources[base]
            if actual is None or expected is None:
                continue
            # GNU's relaxed check allows *any* omitted slot, including a name.
            singleton = plural and one is not None and key == f'msgstr[{one}]'
            editorial = singleton and keep_singular_arguments
            singular = sources['msgid'] or {}
            if editorial:
                for i, arg in singular.items():
                    runtime = expected.get(i)
                    if runtime and runtime.kind == arg.kind:
                        continue
                    runtime_kind = runtime.kind if runtime else None
                    report('source-contract', 'msgid', fields['msgid'].locate(arg.offset),
                           f'argument {i} in singular source ({arg.kind}) conflicts with ' +
                           f'plural source ({runtime_kind or "no argument"})',
                           argument=i, actual=arg.kind, expected=runtime_kind,
                           source_field=base, source_line=(fields[base].locate(runtime.offset)
                                                          if runtime else fields[base].line))
            for i in sorted(expected.keys() | actual.keys()):
                want, got = expected.get(i), actual.get(i)
                if want and got and want.kind == got.kind:
                    continue
                origin = base
                if singleton and got is None:
                    if not editorial or i not in singular or singular[i].kind != want.kind:
                        continue
                    origin = 'msgid'
                    want = singular[i]
                    code = 'singular-missing'
                else:
                    code = 'type' if want and got else 'missing' if want else 'extra'
                location = fields[key].locate(got.offset) if got else fields[key].line
                source_line = fields[origin].locate(want.offset) if want else fields[origin].line
                desired = f'{want.kind} ({want.token})' if want else 'no argument'
                observed = f'{got.kind} ({got.token})' if got else 'no argument'
                report(code, key, location, f'argument {i}: expected {desired}, found {observed}',
                       argument=i, expected=want.kind if want else None,
                       actual=got.kind if got else None, source_line=source_line, source_field=origin)
    return dict(stats), problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', metavar='FILE', nargs='+', help='UTF-8 .po file, or - for stdin')
    parser.add_argument('--json', action='store_true', help='emit a single machine-readable report')
    parser.add_argument('--include-fuzzy', action='store_true', help='also check flagged fuzzy translations')
    parser.add_argument('--keep-singular-arguments', action='store_true',
                        help='also require arguments used in msgid in a proven one-item translation')
    args = parser.parse_args(argv)
    if args.files.count('-') > 1:
        parser.error('stdin may only be specified once')
    files = []
    status = 0
    for name in args.files:
        try:
            raw = sys.stdin.buffer.read() if name == '-' else Path(name).read_bytes()
            stats, problems = lint(raw.decode('utf-8-sig'), args.include_fuzzy, args.keep_singular_arguments)
            if problems:
                status = max(status, 1)
        except (OSError, UnicodeDecodeError, POError) as err:
            stats = None
            problems = [dict(code='input', line=getattr(err, 'line', None), message=str(err))]
            status = 2
        files.append(dict(path=name, stats=stats, diagnostics=problems))
    if args.json:
        print(json.dumps(dict(schema=1, files=files), ensure_ascii=False, indent=2))
    else:
        for item in files:
            for d in item['diagnostics']:
                lead = f"{item['path']}:{d['line']}" if d['line'] else item['path']
                context = f" [{d['context']!r}]" if d.get('context') is not None else ''
                print(f"{lead}: {d['code']} {d.get('field','')}{context}: {d['message']}")
                if d.get('source_line'):
                    print(f"  {d['source_field']} at PO line {d['source_line']}")
                if d.get('references'):
                    print('  #: ' + ' '.join(d['references']))
            if item['stats'] is not None:
                s = item['stats']
                print(f"{item['path']}: {s['checked']} flagged entries, {s['translations']} translations, "
                      f"{len(item['diagnostics'])} findings (skipped {s['fuzzy']} fuzzy, {s['empty']} empty)")
    return status


if __name__ == '__main__':
    raise SystemExit(main())
