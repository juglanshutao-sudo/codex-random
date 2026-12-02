"""Audit source-anchored XLIFF 2.0 code identities, permissions and order."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

NS = '{urn:oasis:names:tc:xliff:document:2.0}'
LIMIT = 16 * 1024 * 1024


class XMLTree(ET.TreeBuilder):
    def __init__(self):
        super().__init__()
        self.depth = 0

    def start(self, tag, attrs):
        self.depth += 1
        if self.depth > 128:
            raise ValueError('XML nesting exceeds the supported depth of 128.')
        return super().start(tag, attrs)

    def end(self, tag):
        self.depth -= 1
        return super().end(tag)

    def doctype(self, name, pubid, system):
        raise ValueError('DTD declarations are outside the input profile.')


class Finding(Exception):
    def __init__(self, level, rule, segment, side, code, detail):
        self.item = dict(level=level, rule=rule, segment=segment, side=side,
                         code=code, detail=detail)


def stop(rule, segment, side, code, detail, level='error'):
    raise Finding(level, rule, segment, side, code, detail)


@dataclass(frozen=True)
class Event:
    role: str
    id: str
    segment: str
    xml: str
    copy_of: str | None
    data_ref: str | None
    can_copy: str
    can_delete: str
    reorder: str
    overlap: str

    @property
    def key(self):
        return self.role, self.id


def inline_events(content, segment, side, data):
    def walk(node):
        tag = node.tag.removeprefix(NS)
        code = node.get('id', node.get('startRef', ''))
        if not node.tag.startswith(NS) or tag not in ('ph', 'pc', 'sc', 'ec'):
            stop('INLINE_OUTSIDE_PROFILE', segment, side, code, f'Inline element {node.tag}', 'review')
        if tag != 'pc' and (len(node) or node.text):
            stop('CODE_NOT_EMPTY', segment, side, code, f'{tag} must be empty.')
        isolated = node.get('isolated', 'no')
        copy = node.get('canCopy', 'yes')
        delete = node.get('canDelete', 'yes')
        reorder = node.get('canReorder', 'yes')
        overlap = node.get('canOverlap', 'no' if tag == 'pc' else 'yes')
        if (any(v not in ('yes', 'no') for v in (isolated, copy, delete, overlap))
                or reorder not in ('yes', 'no', 'firstNo')):
            stop('HINT_VALUE', segment, side, code, 'Unrecognized editing hint.')
        if reorder != 'yes' and (copy, delete) != ('no', 'no'):
            stop('LOCK_HINTS', segment, side, code, 'Locked codes require canCopy=no and canDelete=no.')
        if reorder != 'yes' and tag != 'ph':
            stop('SPAN_ORDER_PROFILE', segment, side, code, 'Locked spanning codes need manual review.', 'review')
        if tag in ('ph', 'pc') and 'isolated' in node.attrib:
            stop('ENDPOINT_ID', segment, side, code, 'isolated applies to sc/ec.')
        paired_end = tag == 'ec' and isolated == 'no'
        identity_attr = 'startRef' if paired_end else 'id'
        if not code or any(c.isspace() for c in code) or ('id' if paired_end else 'startRef') in node.attrib or not node.get(identity_attr):
            stop('ENDPOINT_ID', segment, side, code, f'{tag} needs {identity_attr} alone for identity.')
        if any(a.startswith('subFlows') or a.startswith('{') for a in node.attrib):
            stop('INLINE_ATTRIBUTE_PROFILE', segment, side, code, 'Subflow or namespaced inline attribute.', 'review')

        def event(role, attr):
            ref = node.get(attr)
            if ref is not None and ref not in data:
                stop('DATA_REF', segment, side, code, f'Unknown unit-local data reference {ref}.')
            return Event(role, code, segment, tag, node.get('copyOf'), ref, copy, delete, reorder, overlap)

        if tag == 'pc':
            yield event('open', 'dataRefStart')
            for child in node:
                yield from walk(child)
            yield event('close', 'dataRefEnd')
        else:
            role = {'ph': 'placeholder', 'sc': 'open', 'ec': 'close'}[tag]
            if isolated == 'yes':
                role = 'isolated-' + role
            yield event(role, 'dataRef')

    for child in content:
        yield from walk(child)


def validate_stream(events, side):
    identities, by_key, active = set(), {}, {}
    starts = {}
    for i, e in enumerate(events):
        if e.key in by_key or (e.role != 'close' and e.id in identities):
            stop('DUPLICATE_CODE', e.segment, side, e.id, 'Repeated unit-local code identity.')
        if e.role != 'close':
            identities.add(e.id)
        if e.role == 'open':
            active[e.id] = e
            starts[e.id] = i
        elif e.role.startswith('isolated-'):
            for other in active.values():
                if other.overlap == 'no' or e.overlap == 'no':
                    stop('OVERLAP', e.segment, side, e.id,
                         f'Isolated endpoint inside {other.id} would cross a protected span.')
        elif e.role == 'close':
            start = active.pop(e.id, None)
            if start is None:
                stop('END_LINK', e.segment, side, e.id, 'Closing event has no preceding unclosed start.')
            if (e.can_copy, e.can_delete, e.overlap) != (start.can_copy, start.can_delete, start.overlap):
                stop('PAIR_HINTS', e.segment, side, e.id, 'Paired endpoints disagree on editing hints.')
            for other in reversed(active.values()):
                if starts[other.id] < starts[e.id]:
                    break
                if start.overlap == 'no' or other.overlap == 'no':
                    stop('OVERLAP', e.segment, side, e.id, f'Crossing spans {e.id} and {other.id} forbid overlap.')
        by_key[e.key] = e
    if active:
        e = next(iter(active.values()))
        stop('END_LINK', e.segment, side, e.id, 'Opening event has no closing event in this unit.')
    return by_key


def locked_sequences(events, side):
    group = []
    for e in events:
        if e.reorder == 'no':
            if not group:
                stop('ORDER_SEQUENCE', e.segment, side, e.id,
                     'No adjacent firstNo starts this source sequence.', 'review')
            group.append(e)
        else:
            if group:
                yield group
            group = [e] if e.reorder == 'firstNo' else []
    if group:
        yield group


def copy_cycles(target_index):
    """Find actual cycles among explicit copy links of matching event kinds."""
    finished = set()
    cycles = set()
    for key in target_index:
        if key in finished:
            continue
        trail = []
        steps = {}
        while key in target_index and key not in finished:
            if key in steps:
                cycles.update(trail[steps[key]:])
                break
            steps[key] = len(trail)
            trail.append(key)
            event = target_index[key]
            if event.copy_of is None:
                break
            key = (event.role, event.copy_of)
        finished.update(trail)
    return cycles


def data_additions(source, target):
    """Compare complete logical-code signatures using references scoped to this unit."""
    def by_identity(events):
        grouped = defaultdict(list)
        for event in events:
            grouped[event.id].append(event)
        return grouped

    candidates = defaultdict(list)
    known_refs = set()
    original_ids = set()
    for name, events in by_identity(source).items():
        original_ids.add(name)
        signature = tuple((e.role, e.data_ref) for e in events)
        known_refs.update(e.data_ref for e in events if e.data_ref is not None)
        if all(e.data_ref is not None for e in events):
            candidates[signature].append(dict(id=name, can_copy=events[0].can_copy,
                                              segments=[e.segment for e in events]))
    answers = {}
    for name, events in by_identity(target).items():
        if name in original_ids or any(e.copy_of is not None for e in events):
            continue
        refs = [e.data_ref for e in events]
        if not any(ref is not None for ref in refs):
            continue
        signature = tuple((e.role, e.data_ref) for e in events)
        bases = candidates.get(signature, [])
        if len(bases) > 1:
            action = 'DATA_REUSE_AMBIGUOUS'
        elif bases:
            action = 'permitted-data-reuse' if bases[0]['can_copy'] == 'yes' else 'DATA_REUSE_RESTRICTED'
        elif all(ref is not None and ref not in known_refs for ref in refs):
            action = 'new-data'
        else:
            action = 'DATA_REUSE_UNRESOLVED'
        answers[name] = (action, refs, bases)
    return answers


def compare(unit, source, target, src, trg):
    diagnostics, lineage = unit['diagnostics'], unit['lineage']
    def note(level, rule, e, side, detail):
        diagnostics.append(dict(level=level, rule=rule, segment=e.segment, side=side,
                                code=e.id, detail=detail))

    data_matches = data_additions(source, target)
    reported_data = set()
    cyclic = copy_cycles(trg)
    source_ids = {e.id for e in source}
    for e in source:
        if e.copy_of is not None:
            stop('SOURCE_COPY_PROFILE', e.segment, 'source', e.id,
                 'Source itself has a copyOf chain.', 'review')
    groups = list(locked_sequences(source, 'source'))
    singletons = {g[0].key for g in groups if len(g) == 1}
    for e in source:
        if e.key not in trg:
            if e.can_delete == 'no':
                note('error', 'REQUIRED_MISSING', e, 'source', 'Required source event absent from target.')
            else:
                lineage.append(dict(action='permitted-omission', role=e.role, id=e.id, source=e.segment))
    for e in target:
        s = src.get(e.key)
        if s is not None:
            lineage.append(dict(action='retained', role=e.role, id=e.id, source=s.segment, target=e.segment))
            if s.segment != e.segment:
                note('review', 'SEGMENT_LINEAGE', e, 'target', f'Source ID belongs to another part, {s.segment!r}.')
            if (s.can_copy, s.can_delete) != (e.can_copy, e.can_delete) or (
                    e.reorder != s.reorder and not (s.key in singletons and e.reorder == 'yes')):
                note('review', 'EDIT_HINT_CHANGED', e, 'target', 'Effective editing permissions changed.')
            if e.copy_of is not None:
                note('error', 'COPY_ID_REUSED', e, 'target', 'Copy ID is already used in the source.')
            if s.data_ref != e.data_ref:
                note('review', 'DATA_REF_CHANGED', e, 'target',
                     f'Original data reference changed from {s.data_ref!r} to {e.data_ref!r}.')
            if e.role in ('open', 'close') and e.overlap != s.overlap:
                note('review', 'OVERLAP_HINT_CHANGED', e, 'target', 'Effective overlap permission changed.')
        elif e.id in source_ids:
            note('error', 'CODE_KIND', e, 'target', 'Source identity has a different logical code kind.')
        elif e.key in cyclic:
            note('error', 'COPY_CYCLE', e, 'target', 'Copy lineage forms a cycle without a base.')
        elif e.copy_of is not None:
            base = src.get((e.role, e.copy_of))
            if base is None:
                level = 'review' if (e.role, e.copy_of) in trg else 'error'
                note(level, 'COPY_BASE', e, 'target', f'No direct source base of this kind with ID {e.copy_of!r}.')
            elif base.data_ref is not None or e.data_ref is not None:
                note('error', 'COPY_DATA', e, 'target', 'Explicit copyOf is for codes without original data.')
            elif base.can_copy == 'no':
                note('error', 'COPY_FORBIDDEN', e, 'target', f'Source {base.id} prohibits copying.')
            else:
                lineage.append(dict(action='permitted-copy', role=e.role, id=e.id, base=base.id,
                                    source=base.segment, target=e.segment))
        elif e.id in data_matches:
            action, refs, bases = data_matches[e.id]
            if action in ('permitted-data-reuse', 'new-data'):
                row = dict(action=action, role=e.role, id=e.id, target=e.segment, data_ref=e.data_ref)
                if bases:
                    row.update(base=bases[0]['id'], source=src[e.role, bases[0]['id']].segment)
                lineage.append(row)
            elif e.id not in reported_data:
                explanations = {
                    'DATA_REUSE_RESTRICTED': 'Sole matching source code forbids copying.',
                    'DATA_REUSE_AMBIGUOUS': 'Several source codes have this exact role/reference sequence.',
                    'DATA_REUSE_UNRESOLVED': 'Partial or mixed references do not identify a complete source code.',
                }
                labels = ', '.join(f"{c['id']} (canCopy={c['can_copy']})" for c in bases)
                detail = explanations[action] + ((' Candidates: ' + labels) if labels else '')
                note('review', action, e, 'target', detail)
                diagnostics[-1].update(data_refs=refs, candidates=bases)
                reported_data.add(e.id)
        else:
            note('review', 'ADDED_CODE', e, 'target', 'New target code without an explicit source lineage.')

    positions = {e.key: i for i, e in enumerate(target)}
    for group in groups:
        if len(group) < 2 or not all(e.key in positions for e in group):
            continue
        order = [positions[e.key] for e in group]
        detail = 'Source sequence ' + ' → '.join(e.id for e in group)
        if order != sorted(order):
            note('error', 'ORDER_CHANGED', trg[group[0].key], 'target', detail + ' is inverted.')
        elif order[-1] - order[0] + 1 != len(order):
            note('review', 'ORDER_INTERRUPTED', trg[group[0].key], 'target', detail + ' contains intervening codes.')


def audit_unit(node, file_id):
    unit = dict(file=file_id, unit=node.get('id'), streams={'source': [], 'target': []},
                lineage=[], diagnostics=[])
    try:
        data = set()
        for item in node.findall(f'{NS}originalData/{NS}data'):
            if not item.get('id') or item.get('id') in data:
                stop('DATA_ID', None, 'unit', item.get('id'), 'Missing or duplicate original data identifier.')
            data.add(item.get('id'))
        parts = [p for p in node if p.tag in (NS+'segment', NS+'ignorable')]
        if not parts:
            stop('NO_SEGMENTS', None, 'unit', None, 'No source content parts.')
        seen, source, targets = set(), [], {}
        for i, part in enumerate(parts, 1):
            segment = part.get('id', f'[{i}]')
            if 'id' in part.attrib:
                if not segment or segment in seen:
                    stop('PART_ID', segment, 'unit', None, 'Duplicate or empty content-part ID.')
                seen.add(segment)
            sides = {}
            for side in ('source', 'target'):
                matches = part.findall(NS+side)
                if side == 'target' and not matches:
                    stop('NO_TARGET', segment, side, None, 'No explicit translation available for this part.', 'review')
                if len(matches) != 1:
                    stop('PART_CONTENT', segment, side, None, f'Expected one {side} element.')
                sides[side] = matches[0]
            source.extend(inline_events(sides['source'], segment, 'source', data))
            try:
                order = int(sides['target'].get('order', i))
            except ValueError:
                order = 0
            if order not in range(1, len(parts)+1) or order in targets:
                stop('TARGET_ORDER', segment, 'target', None, 'Invalid or conflicting target part position.')
            targets[order] = list(inline_events(sides['target'], segment, 'target', data))
        target = [e for position in sorted(targets) for e in targets[position]]
        for side, events in (('source', source), ('target', target)):
            for e in events:
                if e.role != 'close' and e.id in seen:
                    stop('ID_COLLISION', e.segment, side, e.id, 'Part and inline IDs share the same unit namespace.')
            unit['streams'][side] = [asdict(e) for e in events]
        src = validate_stream(source, 'source')
        trg = validate_stream(target, 'target')
        compare(unit, source, target, src, trg)
    except Finding as issue:
        unit['diagnostics'].append(issue.item)
    unit['status'] = status(unit['diagnostics'])
    return unit


def status(diagnostics):
    levels = {d['level'] for d in diagnostics}
    if 'error' in levels:
        return 'violation'
    return 'review' if 'review' in levels else 'clear'


def audit(raw):
    if len(raw) > LIMIT:
        raise ValueError('File exceeds the 16 MiB profile limit.')
    root = ET.fromstring(raw, parser=ET.XMLParser(target=XMLTree()))
    if root.tag != NS+'xliff' or root.get('version') != '2.0':
        raise ValueError('Expected an XLIFF 2.0 root with its OASIS namespace.')
    files = root.findall(NS+'file')
    if not files:
        raise ValueError('No XLIFF file elements.')
    file_ids = set()
    units = []

    def gather(container):
        for child in container:
            if child.tag == NS+'group':
                yield from gather(child)
            elif child.tag == NS+'unit':
                yield child

    for file in files:
        fid = file.get('id')
        if not fid or fid in file_ids:
            raise ValueError('Missing or duplicate file id.')
        file_ids.add(fid)
        seen = set()
        for unit in gather(file):
            uid = unit.get('id')
            if not uid or uid in seen:
                raise ValueError(f'Missing or duplicate unit id within file {fid!r}.')
            seen.add(uid)
            units.append(audit_unit(unit, fid))
        if not seen:
            raise ValueError(f'File {fid!r} has no auditable units.')
    totals = Counter(u['status'] for u in units)
    return dict(profile='xliff-2.0-source-anchored/v3', units=units,
                summary={key: totals[key] for key in ('clear', 'review', 'violation')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--json', action='store_true', help='print ordered event evidence and lineage')
    args = parser.parse_args()
    try:
        with args.file.open('rb') as f:
            report = audit(f.read(LIMIT+1))
    except (ValueError, ET.ParseError, OSError, LookupError) as err:
        parser.exit(2, f'inline-vow: {err}\n')
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for u in report['units']:
            print(f"{u['status']:9}  {u['file']} / {u['unit']}")
            for d in u['diagnostics']:
                print(f"  {d['rule']}  {d['side']} {d['segment'] or '—'}  {d['code'] or '—'}  {d['detail']}")
        print('  '.join(f'{v} {k}' for k, v in report['summary'].items()))
    return 1 if any(u['status'] != 'clear' for u in report['units']) else 0


if __name__ == '__main__':
    sys.exit(main())
