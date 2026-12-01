#!/usr/bin/env python3
"""Audit the internal cross-references in one journal article."""
import argparse
from collections import Counter, defaultdict
from contextlib import nullcontext
from dataclasses import asdict, dataclass, field
import json
import re
import sys
from xml.parsers import expat

VERSION = '1.0'
XML_NS = 'http://www.w3.org/XML/1998/namespace'
NS_SEP = '\x1f'
XML_SPACE = re.compile(r'[ \t\r\n]+')
TYPES = {
    'aff': ('aff', 'aff-alternatives'), 'app': ('app', 'app-group'),
    'award': ('award-id', 'award-group'), 'bibr': ('ref', 'element-citation', 'mixed-citation'),
    'bio': ('bio',), 'boxed-text': ('boxed-text',), 'chem': ('chem-struct', 'chem-struct-wrap'),
    'collab': ('collab',), 'contrib': ('contrib',), 'corresp': ('corresp',),
    'disp-formula': ('disp-formula', 'disp-formula-group'), 'fig': ('fig', 'fig-group'),
    'fn': ('fn',), 'kwd': ('kwd', 'compound-kwd'), 'list': ('list', 'list-item', 'def-list', 'def-item'),
    'sec': ('sec',), 'statement': ('statement',),
    'supplementary-material': ('supplementary-material', 'inline-supplementary-material'),
    'table': ('table-wrap', 'table-wrap-group'), 'table-fn': ('fn',),
    'author-notes': ('author-notes',)
}


@dataclass(frozen=True)
class Place:
    path: str
    line: int
    column: int
    name: str
    uri: str


@dataclass
class Frame:
    place: Place
    table_foot: bool
    children: Counter = field(default_factory=Counter)


@dataclass
class Callout:
    place: Place
    kind: str
    rid: str
    custom: str


class InputError(ValueError):
    pass


def tokens(value):
    return XML_SPACE.split(value.strip(' \t\r\n')) if value.strip(' \t\r\n') else []


class Inventory:
    def __init__(self):
        self.stack = []
        self.namespace = None
        self.prefixes = {}
        self.ids = defaultdict(list)
        self.callouts = []
        self.parser = expat.ParserCreate(namespace_separator=NS_SEP)
        self.parser.StartElementHandler = self.start
        self.parser.EndElementHandler = lambda name: self.stack.pop()
        self.parser.EntityDeclHandler = self.reject_entity
        self.parser.SkippedEntityHandler = self.reject_entity

    def reject_entity(self, name, *args):
        raise InputError(f'Entity "{name}" requires expansion. Supply XML using literal Unicode or numeric references.')

    def start(self, expanded_name, attrs):
        uri, _, name = expanded_name.rpartition(NS_SEP)
        parent = self.stack[-1] if self.stack else None
        if parent is None:
            if name != 'article':
                raise InputError(f'Expected an article root, found <{name}>.')
            self.namespace = uri
        prefix = ''
        if uri:
            prefix = self.prefixes.setdefault(uri, f'n{len(self.prefixes) + 1}') + ':'
        index = 1
        if parent:
            parent.children[expanded_name] += 1
            index = parent.children[expanded_name]
        path = (parent.place.path if parent else '') + f'/{prefix}{name}[{index}]'
        place = Place(path, self.parser.CurrentLineNumber, self.parser.CurrentColumnNumber + 1, name, uri)
        in_foot = (parent.table_foot if parent else False) or (uri == self.namespace and name == 'table-wrap-foot')
        self.stack.append(Frame(place, in_foot))
        for attr in dict.fromkeys((attrs.get('id'), attrs.get(XML_NS + NS_SEP + 'id'))):
            if attr:
                self.ids[attr].append((place, in_foot))
        if uri == self.namespace and name == 'xref':
            self.callouts.append(Callout(place, attrs.get('ref-type', ''), attrs.get('rid', ''), attrs.get('custom-type', '')))


def audit(stream, source, include_links=False):
    inv = Inventory()
    try:
        inv.parser.ParseFile(stream)
    except expat.ExpatError as exc:
        raise InputError(f'XML at line {exc.lineno}, column {exc.offset + 1}: {expat.ErrorString(exc.code)}') from exc
    findings = []
    links = []
    counts = Counter()

    def issue(code, where, detail, token=None, related=(), severity='error'):
        findings.append(dict(code=code, severity=severity, location=asdict(where), message=detail,
                             rid=token, related=[asdict(p) for p in related]))

    for token, hits in inv.ids.items():
        if len(hits) > 1:
            locations = [p for p, _ in hits]
            issue('duplicate-id', locations[0], 'Assign each owner a unique ID and update its callers.', token, locations[1:])
    for xref in inv.callouts:
        ids = tokens(xref.rid)
        if not ids:
            issue('missing-rid', xref.place, 'Supply an internal target ID or change the callout markup.')
        if xref.kind == 'custom' and not xref.custom.strip():
            issue('missing-custom-type', xref.place, 'Name the custom reference type in @custom-type.', severity='warning')
        seen = set()
        for token in ids:
            if token in seen:
                issue('repeated-rid', xref.place, 'The same target occurs twice in this callout.', token, severity='warning')
            seen.add(token)
            hits = inv.ids.get(token, [])
            owners = [p for p, _ in hits]
            if not hits:
                status = 'missing-target'
                issue(status, xref.place, 'Check the target spelling or restore the missing ID.', token)
            elif len(hits) > 1:
                status = 'ambiguous-target'
                issue(status, xref.place, 'Choose the intended owner after resolving the duplicate ID.', token, owners)
            elif xref.kind in TYPES:
                owner, in_foot = hits[0]
                matches = owner.uri == inv.namespace and owner.name in TYPES[xref.kind]
                if xref.kind == 'table-fn':
                    matches = matches and in_foot
                if matches:
                    status = 'matched'
                else:
                    status = 'wrong-type'
                    expected = ' or '.join(TYPES[xref.kind]) + (' in table-wrap-foot' if xref.kind == 'table-fn' else '')
                    issue(status, xref.place, f'@ref-type="{xref.kind}" expects {expected}. Inspect the linked element.', token, owners)
            else:
                status = 'resolved-untyped'
            counts[status] += 1
            if include_links:
                links.append(dict(source=asdict(xref.place), rid=token, ref_type=xref.kind, status=status,
                                  targets=[asdict(p) for p in owners]))
    findings.sort(key=lambda x: (x['location']['line'], x['location']['column']))
    report = dict(schema_version=1, source=source, namespaces={v:k for k,v in inv.prefixes.items()},
                  summary=dict(xrefs=len(inv.callouts), tokens=sum(counts.values()), distinct_ids=len(inv.ids),
                               edge_status=dict(sorted(counts.items())), errors=sum(i['severity']=='error' for i in findings),
                               warnings=sum(i['severity']=='warning' for i in findings)), findings=findings)
    if include_links:
        report['links'] = links
    return report


def human(report):
    s = report['summary']
    print(f"{report['source']} | {s['xrefs']} callouts | {s['tokens']} target tokens | {s['errors']} errors | {s['warnings']} warnings")
    if report['namespaces']:
        print('XPath namespaces', json.dumps(report['namespaces'], ensure_ascii=False))
    for item in report['findings']:
        p = item['location']
        token = f" [{item['rid']}]" if item['rid'] else ''
        print(f"{p['line']}:{p['column']} {item['severity'].upper()} {item['code']}{token} {p['path']}")
        print('  ' + item['message'])
        for r in item['related']:
            print(f"  -> {r['line']}:{r['column']} {r['path']}")
    for edge in report.get('links', []):
        print(f"{edge['source']['path']} -> {edge['rid']} [{edge['status']}]")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('article', help='article XML file or - for standard input')
    ap.add_argument('--format', choices=('text','json'), default='text')
    ap.add_argument('--links', action='store_true', help='also list every target token and its resolution')
    ap.add_argument('--version', action='version', version=VERSION)
    args = ap.parse_args(argv)
    try:
        with (nullcontext(sys.stdin.buffer) if args.article == '-' else open(args.article, 'rb')) as stream:
            report = audit(stream, args.article, args.links)
    except (OSError, InputError, LookupError, ValueError) as exc:
        print(f'{ap.prog}: {exc}', file=sys.stderr)
        return 2
    if args.format == 'json':
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        human(report)
    return int(report['summary']['errors'] > 0)


if __name__ == '__main__':
    raise SystemExit(main())
