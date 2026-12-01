"""RIS Concord: two-source candidate review and provenance-preserving export."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile
import unicodedata
from urllib.parse import unquote, urlsplit

LINE = re.compile(r'^([A-Z0-9]{2})  -(?: (.*))?$')
FAMILY = {'T1': 'TI', 'A1': 'AU', 'Y1': 'PY'}
UNION = {'KW', 'UR', 'N1'}
VERSION = 'ris-concord/1'


def parse(text):
    records, fields = [], []
    for lineno, line in enumerate(text.removeprefix('\ufeff').splitlines(), 1):
        match = LINE.fullmatch(line)
        if match:
            tag, value = match.group(1), match.group(2) or ''
            if tag == 'TY':
                if fields or not value.strip():
                    raise ValueError(f'line {lineno}: unexpected or empty TY')
            elif not fields:
                raise ValueError(f'line {lineno}: expected TY')
            if tag == 'ER':
                if value.strip():
                    raise ValueError(f'line {lineno}: ER has content')
                records.append(fields)
                fields = []
            else:
                fields.append([tag, value])
        elif line.startswith('  ') and fields:
            fields[-1][1] += '\n' + line[2:]
        elif line.strip():
            raise ValueError(f'line {lineno}: malformed tag or unindented continuation')
    if fields:
        raise ValueError('missing ER at end of file')
    return records


def serialize(records):
    lines = []
    for fields in records:
        for tag, value in fields:
            lines.append(f'{tag}  - ' + value.replace('\n', '\n  '))
        lines.extend(['ER  - ', ''])
    return '\n'.join(lines)


def norm(text):
    return ' '.join(re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', text).casefold()))


def identifier(value):
    value = value.strip()
    if re.match(r'^https?://', value, re.I):
        parsed = urlsplit(value)
        if parsed.netloc.lower() not in {'doi.org', 'dx.doi.org'}:
            return None
        value = unquote(parsed.path[1:])
    else:
        value = re.sub(r'^doi:\s*', '', value, flags=re.I)
    return value.casefold() if re.fullmatch(r'10\.\d{4,9}/\S+', value, re.I) else None


def signature(fields):
    grouped = defaultdict(list)
    for tag, val in fields:
        grouped[FAMILY.get(tag, tag)].append(val)
    dois = set(filter(None, (identifier(val) for val in grouped['DO'])))
    for val in grouped['UR']:
        if re.match(r'^https?://(?:dx\.)?doi\.org/', val, re.I):
            dois.update(filter(None, [identifier(val)]))
    title = norm(next(iter(grouped['TI']), ''))
    author = norm(next(iter(grouped['AU']), '').split(',')[0])
    year = re.match(r'^(\d{4})(?:\D|$)', next(iter(grouped['PY'] or grouped['DA']), ''))
    key = (title, author, year[1]) if title and author and year else None
    return dois, key


def snapshot(left, right):
    records, hashes, hits = {}, {}, defaultdict(set)
    index = defaultdict(list)
    for side, path in [('L', left), ('R', right)]:
        raw = path.read_bytes()
        hashes[side] = sha256(raw).hexdigest()
        try:
            parsed = parse(raw.decode('utf-8-sig'))
        except ValueError as err:
            raise ValueError(f'{path}: {err}') from err
        for i, row in enumerate(parsed, 1):
            rid = f'{side}{i}'
            records[rid] = row
            dois, key = signature(row)
            keys = [('DOI', d) for d in sorted(dois)]
            if key:
                keys.append(('title-author-year', key))
            for label, value in keys:
                if side == 'L':
                    index[label, value].append(rid)
                else:
                    for other in index[label, value]:
                        hits[other, rid].add(label)
    pairs = {}
    for (a, b), reasons in hits.items():
        left_doi, right_doi = signature(records[a])[0], signature(records[b])[0]
        conflict = len(left_doi | right_doi) > 1
        pairs[a + ':' + b] = dict(reasons=sorted(reasons), doi_conflict=conflict)
    return records, hashes, pairs


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def publish(path, writer):
    if path.exists():
        raise ValueError(f'output already exists: {path}')
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        stage = Path(temp) / 'bundle'
        stage.mkdir()
        writer(stage)
        stage.rename(path)


def scan(left, right, out):
    records, hashes, pairs = snapshot(left, right)
    def write(stage):
        dump(stage/'candidates.json', {'records': records, 'pairs': pairs})
        dump(stage/'decisions.json', {'schema': VERSION, 'inputs': hashes,
             'pairs': dict.fromkeys(pairs, 'pending'), 'field_source': {}})
    publish(out, write)
    print(f'{len(records)} records; {len(pairs)} cross-source candidates')


def clusters(records, pairs, decisions):
    parents = {rid: rid for rid in records}
    def root(rid):
        while parents[rid] != rid:
            parents[rid] = parents[parents[rid]]
            rid = parents[rid]
        return rid
    if not isinstance(decisions, dict) or decisions.keys() != pairs.keys():
        raise ValueError('candidate IDs differ from scan')
    for key, action in decisions.items():
        a, b = key.split(':')
        if action == 'merge':
            parents[root(b)] = root(a)
        elif action != 'separate':
            raise ValueError(f'{key}: choose merge or separate')
    groups = defaultdict(list)
    for rid in records:
        groups[root(rid)].append(rid)
    for key, action in decisions.items():
        a, b = key.split(':')
        if action == 'separate' and root(a) == root(b):
            raise ValueError(f'{key}: contradictory transitive decisions')
    for group in groups.values():
        dois = set.union(*(signature(records[r])[0] for r in group))
        if len(group) > 1 and len(dois) > 1:
            raise ValueError(f'{group}: conflicting DOI values, keep separate')
    return list(groups.values())


def select_fields(group, records, choices):
    families = defaultdict(lambda: defaultdict(list))
    for rid in group:
        for number, (tag, value) in enumerate(records[rid], 1):
            families[FAMILY.get(tag, tag)][rid].append((rid, number, tag, value))
    if not isinstance(choices, dict) or set(choices) - families.keys():
        raise ValueError(f'{group}: unknown field selection')
    selected = []
    for family, sources in families.items():
        if family in choices and (not isinstance(choices[family], str) or choices[family] not in sources):
            raise ValueError(f'{family}: source outside group or missing field')
        if family in UNION and family not in choices and len(group) > 1:
            seen = set()
            for items in sources.values():
                for item in items:
                    if item[3] not in seen:
                        selected.append(item)
                        seen.add(item[3])
        else:
            preferred = choices.get(family, next(iter(sources)))
            selected.extend(sources[preferred])
    if len(group) == 1:
        selected.sort(key=lambda item: item[1])
    return selected


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key {key!r}: keep just one decision')
        result[key] = value
    return result


def resolve(left, right, decision_path):
    records, hashes, pairs = snapshot(left, right)
    plan = json.loads(decision_path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    if not isinstance(plan, dict) or plan.get('schema') != VERSION or plan.get('inputs') != hashes:
        raise ValueError('plan version or source fingerprints differ from scan')
    groups = clusters(records, pairs, plan.get('pairs'))
    choices = plan.get('field_source')
    if not isinstance(choices, dict) or set(choices) - {g[0] for g in groups}:
        raise ValueError('field_source keys must name first input member of a group')
    result, traces = [], []
    for group in groups:
        items = select_fields(group, records, choices.get(group[0], {}))
        result.append([[tag, val] for _, _, tag, val in items])
        traces.append({'members': group, 'field_origins': [[rid, index] for rid, index, _, _ in items]})
    return records, hashes, pairs, plan, result, traces


def preview(left, right, decision_path):
    records, _, pairs, plan, _, traces = resolve(left, right, decision_path)
    by_member = {rid: trace['members'][0] for trace in traces for rid in trace['members']}
    edges = defaultdict(list)
    for pair, action in plan['pairs'].items():
        if action == 'merge':
            a, b = pair.split(':')
            edges[by_member[a]].append({'members': [a, b], 'evidence': pairs[pair]['reasons']})
    changes = []
    for trace in traces:
        group = trace['members']
        if len(group) == 1:
            continue
        selected = {tuple(origin) for origin in trace['field_origins']}
        fields = defaultdict(list)
        for rid in group:
            for i, (tag, value) in enumerate(records[rid], 1):
                fields[FAMILY.get(tag, tag)].append(
                    {'origin': [rid, i], 'tag': tag, 'value': value, 'selected': (rid, i) in selected})
        differences = {}
        for family, variants in fields.items():
            by_source = {rid: [] for rid in group}
            for entry in variants:
                by_source[entry['origin'][0]].append((entry['tag'], entry['value']))
            if len({tuple(values) for values in by_source.values()}) > 1:
                differences[family] = variants
        direct = edges[group[0]]
        changes.append({'members': group, 'direct_merges': direct,
                        'indirect_pair_count': len(group) * (len(group) - 1) // 2 - len(direct),
                        'field_differences': differences})
    return {'source_count': len(records), 'output_count': len(traces), 'merges': changes}


def export(left, right, decision_path, out):
    records, hashes, _, plan, result, traces = resolve(left, right, decision_path)
    output = serialize(result)
    if parse(output) != result:
        raise ValueError('output failed RIS round trip')
    def write(stage):
        (stage/'merged.ris').write_text(output, encoding='utf-8')
        dump(stage/'audit.json', {'inputs': hashes, 'source_records': records, 'decisions': plan,
             'output_sha256': sha256(output.encode()).hexdigest(), 'output_records': traces})
    publish(out, write)
    print(f'{len(records)} source records -> {len(result)} exported records')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('scan', 'preview', 'export'):
        cmd = sub.add_parser(name)
        cmd.add_argument('left', type=Path)
        cmd.add_argument('right', type=Path)
        if name != 'scan':
            cmd.add_argument('decisions', type=Path)
        if name != 'preview':
            cmd.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'scan':
            scan(args.left, args.right, args.output)
        elif args.command == 'preview':
            print(json.dumps(preview(args.left, args.right, args.decisions), ensure_ascii=False, indent=2))
        else:
            export(args.left, args.right, args.decisions, args.output)
    except (ValueError, OSError) as err:
        parser.exit(2, f'concord: {err}\n')

if __name__ == '__main__':
    main()
