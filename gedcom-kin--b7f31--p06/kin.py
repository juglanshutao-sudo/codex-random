"""Read and audit the direct family memberships in a GEDCOM export."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import sys

XREF = r'@[^@\s]+@'
LINE = re.compile(rf'([0-9]{{1,3}}) +(?:({XREF}) +)?([A-Z_][A-Z_0-9]*)(?: +(.*))?')
TAGS = {'INDI': {'FAMS', 'FAMC'}, 'FAM': {'HUSB', 'WIFE', 'CHIL'}}


class InputError(ValueError):
    pass


@dataclass
class Record:
    id: str
    kind: str
    line: int
    claims: list[dict] = field(default_factory=list)


def parse(data: bytes):
    unicode16 = data.startswith((b'\xff\xfe', b'\xfe\xff'))
    try:
        text = data.decode('utf-16' if unicode16 else 'utf-8-sig')
    except UnicodeError as exc:
        raise InputError('Unsupported encoding. Export UTF-8, or GEDCOM 5.5.1 UTF-16 with BOM.') from exc
    lines = re.split(r'\r\n|\r|\n', text)
    if lines[-1] == '':
        lines.pop()
    records = []
    stack = []
    claim = None
    version = encoding = None
    for n, line in enumerate(lines, 1):
        match = LINE.fullmatch(line)
        if not match:
            raise InputError(f'Line {n}: expected a GEDCOM level, tag and optional value.')
        level, xref, tag, value = match.groups()
        depth = int(level)
        if depth > len(stack) or (depth > 0 and xref):
            raise InputError(f'Line {n}: invalid nesting or subordinate record identifier.')
        stack[depth:] = [tag]
        if depth == 0:
            record = Record(xref or f'#L{n}', tag, n)
            records.append(record)
        if stack == ['HEAD', 'GEDC', 'VERS']:
            version = value
        if stack == ['HEAD', 'CHAR']:
            encoding = value
        if depth <= 1:
            claim = None
        if depth == 1 and tag in TAGS.get(record.kind, ()):
            claim = {'owner': record.id, 'tag': tag, 'target': value or '', 'line': n}
            record.claims.append(claim)
        if depth == 2 and claim and claim['tag'] == 'FAMC' and tag in {'PEDI', 'STAT'}:
            claim.setdefault('qualifiers', []).append({'tag': tag, 'value': value or '', 'line': n})
    if not records or records[0].kind != 'HEAD' or records[-1].kind != 'TRLR':
        raise InputError('Expected an opening HEAD and a closing TRLR record.')
    if any(r.kind in {'HEAD', 'TRLR'} for r in records[1:-1]):
        raise InputError('Found a second HEAD or an early TRLR.')
    if version != '5.5.1' and not re.fullmatch(r'7\.0(?:\.[0-9]+)?', version or ''):
        raise InputError(f'Unsupported HEAD.GEDC.VERS: {version!r}. Expected 5.5.1 or 7.0.x.')
    if (unicode16 and version != '5.5.1') or (encoding and encoding.upper() not in {'ASCII','UTF-8','UNICODE'}):
        raise InputError('Unsupported text encoding for this GEDCOM version. Export UTF-8.')
    return version, records


def components(graph, reverse):
    """Iterative Kosaraju traversal, independent of Python's recursion limit."""
    seen = set()
    order = []
    for start in sorted(graph):
        if start in seen:
            continue
        seen.add(start)
        stack = [(start, iter(graph[start]))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                order.append(node)
                stack.pop()
            elif child not in seen:
                seen.add(child)
                stack.append((child, iter(graph[child])))
    seen.clear()
    for start in reversed(order):
        if start in seen:
            continue
        group = {start}
        seen.add(start)
        todo = [start]
        while todo:
            for parent in reverse[todo.pop()]:
                if parent not in seen:
                    seen.add(parent)
                    group.add(parent)
                    todo.append(parent)
        yield group


def cycle_witness(group, graph):
    anchor = min(group)
    todo = deque([anchor])
    previous = {anchor: None}
    while todo:
        node = todo.popleft()
        for child in graph[node]:
            if child not in group:
                continue
            if child == anchor:
                path = [node]
                while previous[path[-1]] is not None:
                    path.append(previous[path[-1]])
                return list(reversed(path)) + [anchor]
            if child not in previous:
                previous[child] = node
                todo.append(child)
    raise AssertionError('Expected a cycle in a nontrivial strong component')


def issue(code, severity, message, lines, **extra):
    return dict(code=code, severity=severity, lines=sorted(set(lines)), message=message, **extra)


def cycle_groups(arcs, include):
    graph, reverse = defaultdict(list), defaultdict(list)
    for (a, b), link in arcs.items():
        if include(link):
            graph[a].append(b)
            graph[b]
            reverse[b].append(a)
    for targets in graph.values():
        targets.sort()
    for group in components(graph, reverse):
        if len(group) > 1:
            yield group, cycle_witness(group, graph)


def has_uncontested_pair(link):
    if not link['reciprocal']:
        return False
    if link['role'] == 'partner':
        return True
    # Multiple FAMC claims can coexist, e.g. adopted/proven and birth/disproven.
    for claim in link['claims']:
        if claim['tag'] == 'FAMC':
            statuses = {q['value'].upper() for q in claim.get('qualifiers', []) if q['tag'] == 'STAT'}
            if statuses <= {'PROVEN'}:
                return True
    return False


def cycle_findings(arcs):
    # A smaller reciprocal cycle can be hidden inside a larger SCC of weak links.
    groups = list(cycle_groups(arcs, lambda m: True))
    if not groups:
        return []
    owner = {node: index for index, (group, _) in enumerate(groups) for node in group}
    selected = [('includes-one-sided', path) for _, path in groups]
    for basis, include in [('reciprocal-qualified', lambda m: m['reciprocal']),
                           ('reciprocal-uncontested', has_uncontested_pair)]:
        best = {}
        for _, path in cycle_groups(arcs, include):
            index = owner[path[0]]
            if index not in best or (len(path), path) < (len(best[index]), best[index]):
                best[index] = path
        for index, path in best.items():
            selected[index] = basis, path
    findings = []
    for (group, _), (basis, path) in zip(groups, selected):
        hops = []
        lines = []
        for a, b in zip(path, path[1:]):
            link = arcs[a, b]
            hops.append(dict(source=a, target=b, **link))
            lines.extend(c['line'] for c in link['claims'])
        findings.append(issue('ANCESTRY_CYCLE', 'review', 'Recorded memberships form a loop: ' + ' -> '.join(path), lines,
                              subjects=sorted(group), path=path, component=sorted(group), basis=basis, hops=hops))
    return findings


def audit(data):
    version, records = parse(data)
    index = defaultdict(list)
    for record in records:
        index[record.id].append(record)
    findings = []
    for name, same in index.items():
        if len(same) > 1:
            findings.append(issue('DUPLICATE_ID', 'error', f'{name} identifies several records.', [r.line for r in same], subjects=[name], definitions=[dict(id=r.id, kind=r.kind, line=r.line) for r in same]))
        if name == '@VOID@' and version.startswith('7.'):
            findings.append(issue('RESERVED_ID', 'error', '@VOID@ is reserved for unknown targets.', [r.line for r in same], subjects=[name]))
    pairs = defaultdict(list)
    void_count = 0
    for record in records:
        if len(index[record.id]) > 1 or (record.id == '@VOID@' and version.startswith('7.')):
            continue
        for claim in record.claims:
            target, tag, n = claim['target'], claim['tag'], claim['line']
            if target == '@VOID@' and version.startswith('7.'):
                void_count += 1
                continue
            prefix = f'{record.id} {tag} {target}'
            context = dict(subjects=[record.id, target], declaration=claim)
            expected = 'FAM' if record.kind == 'INDI' else 'INDI'
            matches = index.get(target, [])
            if not re.fullmatch(XREF, target):
                findings.append(issue('BAD_POINTER', 'error', prefix + ' requires one @identifier@.', [n], **context))
            elif not matches:
                findings.append(issue('DANGLING', 'error', prefix + ' has no target record.', [n], **context))
            elif len(matches) > 1:
                findings.append(issue('AMBIGUOUS', 'error', prefix + ' has several possible targets.', [n] + [r.line for r in matches], **context))
            elif matches[0].kind != expected:
                findings.append(issue('WRONG_TYPE', 'error', prefix + f' expects {expected}, found {matches[0].kind}.', [n, matches[0].line], **context))
            else:
                person, family = (record.id, target) if record.kind == 'INDI' else (target, record.id)
                role = 'child' if tag in {'FAMC', 'CHIL'} else 'partner'
                pairs[person, family, role].append(claim)
    links = []
    arcs = {}
    for (person, family, role), claims in sorted(pairs.items()):
        owners = {c['owner'] for c in claims}
        reciprocal = len(owners) == 2
        link = dict(person=person, family=family, role=role, reciprocal=reciprocal, claims=claims)
        links.append(link)
        if not reciprocal:
            missing = person if family in owners else family
            expected = ('FAMC' if role == 'child' else 'FAMS') if missing == person else ('CHIL' if role == 'child' else 'HUSB or WIFE')
            findings.append(issue('ONE_SIDED', 'warning', f'{person} / {family} ({role}): check {expected} in {missing}.', [c['line'] for c in claims] + [index[missing][0].line], subjects=[person, family], person=person, family=family, role=role, missing_side=missing, declarations=claims))
        a, b = (family, person) if role == 'child' else (person, family)
        arcs[a, b] = link
    findings.extend(cycle_findings(arcs))
    findings.sort(key=lambda f: (f['lines'][0], f['code'], f['message']))
    count = Counter(r.kind for r in records)
    return dict(schema=1, gedcom_version=version, summary=dict(people=count['INDI'], families=count['FAM'], memberships=len(links), reciprocal=sum(link['reciprocal'] for link in links), void_placeholders=void_count, findings=len(findings)), findings=findings, memberships=links, records=[dict(id=r.id, kind=r.kind, line=r.line, declarations=r.claims) for r in records if r.kind in TAGS])


def text_report(report):
    summary = report['summary']
    print(f"GEDCOM {report['gedcom_version']} | {summary['people']} people, {summary['families']} families | {summary['reciprocal']}/{summary['memberships']} reciprocal memberships | {summary['findings']} findings")
    for finding in report['findings']:
        print_finding(finding)


def print_finding(finding):
    lines = ', '.join(str(n) for n in finding['lines'])
    print(f"[{finding['severity']}] {finding['code']}  {finding['message']}  [lines {lines}]")
    if finding['code'] == 'ANCESTRY_CYCLE':
        print(f"  Witness: {finding['basis']}")
        for hop in finding['hops']:
            sides = 'reciprocal' if hop['reciprocal'] else 'one-sided'
            evidence = []
            for claim in hop['claims']:
                detail = f"{claim['tag']} L{claim['line']}"
                for q in claim.get('qualifiers', []):
                    detail += f" [{q['tag']} {q['value']} L{q['line']}]"
                evidence.append(detail)
            print(f"  {hop['source']} -> {hop['target']} ({sides})  {', '.join(evidence)}")


def main(argv=None):
    parser = argparse.ArgumentParser(description='Trace GEDCOM family links back to their declarations.')
    parser.add_argument('file', help='GEDCOM export or - for standard input')
    parser.add_argument('--json', action='store_true', help='emit a complete, machine-readable evidence report')
    parser.add_argument('--show', metavar='XREF', help='inspect direct declarations, resolved memberships and findings for an identifier')
    args = parser.parse_args(argv)
    try:
        data = sys.stdin.buffer.read() if args.file == '-' else Path(args.file).read_bytes()
        report = audit(data)
        if args.show:
            selected = [r for r in report['records'] if r['id'] == args.show]
            if not selected:
                raise InputError(f'No person or family named {args.show}.')
            links = [m for m in report['memberships'] if args.show in (m['person'], m['family'])]
            related = [f for f in report['findings'] if args.show in f['subjects']]
            view = {'record': selected[0] if len(selected) == 1 else None,
                    'records': selected, 'memberships': links, 'findings': related}
            if args.json:
                print(json.dumps(view, ensure_ascii=False, indent=2))
            else:
                for record in selected:
                    print(f"{record['id']} {record['kind']} [line {record['line']}]")
                    for declaration in record['declarations']:
                        print(f"  L{declaration['line']}  {declaration['tag']} {declaration['target']}")
                print(f'{len(links)} resolved memberships, {len(related)} findings')
                for finding in related:
                    print_finding(finding)
                for link in links:
                    print(f"  {link['person']} / {link['family']} ({link['role']}, {'reciprocal' if link['reciprocal'] else 'one-sided'})")
                    for claim in link['claims']:
                        print(f"    L{claim['line']}  {claim['owner']} {claim['tag']} {claim['target']}")
                        for q in claim.get('qualifiers', []):
                            print(f"      L{q['line']}  {q['tag']} {q['value']}")
            return 0
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            text_report(report)
        return int(bool(report['findings']))
    except (OSError, InputError) as exc:
        print(f'gedcom-kin: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
