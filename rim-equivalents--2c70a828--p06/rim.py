#!/usr/bin/env python3
"""Rim Equivalents · auditable archaeological pottery quantification."""
import argparse
import csv
import hashlib
import json
import re
import sys
import tempfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

SHERDS = ('id', 'context', 'fabric', 'form', 'part', 'rim_percent', 'source')
JOINS = ('left', 'right', 'status', 'evidence')
DIMENSIONS = ('context', 'fabric', 'form')
SCOPE = ('Maximum vessels = distinct connected components represented by the registered '
         'sherds in this scope, after all confirmed same-vessel links. Includes isolated '
         'and non-rim sherds. A component can occur in multiple groups. Never add local '
         'component counts. Minimum number of vessels (MNV) was not assessed.')

class Invalid(ValueError):
    pass

def read_csv(path, fields):
    rows = []
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle, strict=True)
        if not reader.fieldnames or sorted(reader.fieldnames) != sorted(fields):
            raise Invalid(f'{path.name}: expected columns {",".join(fields)}')
        for row in reader:
            if None in row or None in row.values():
                raise Invalid(f'{path.name}:{reader.line_num}: wrong number of cells')
            clean = {key: value.strip() for key, value in row.items()}
            rows.append((f'{path.name}:{reader.line_num}', clean))
    return rows

def load(source):
    sherds = {}
    for where, row in read_csv(source/'sherds.csv', SHERDS):
        sid = row['id']
        if not all(row[k] for k in ('id', 'context', 'fabric', 'part', 'source')):
            raise Invalid(f'{where}: id, context, fabric, part and source required')
        if sid in sherds:
            raise Invalid(f'{where}: duplicate sherd {sid}')
        if row['part'] not in ('rim', 'body', 'base', 'handle', 'other'):
            raise Invalid(f'{where}: {sid}: invalid part')
        pct = row['rim_percent']
        if pct:
            if row['part'] != 'rim':
                raise Invalid(f'{where}: {sid}: only a rim takes a percent')
            if not re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,4})?', pct) or Decimal(pct) > 100:
                raise Invalid(f'{where}: {sid}: expected 0 to 100 percent (up to 4 decimal places)')
        sherds[sid] = row
    if not sherds:
        raise Invalid('sherds.csv: at least one sherd required')
    joins = []
    seen = set()
    for where, row in read_csv(source/'joins.csv', JOINS):
        a, b = row['left'], row['right']
        if a not in sherds or b not in sherds or a == b:
            raise Invalid(f'{where}: invalid endpoints {a!r}, {b!r}')
        if row['status'] not in ('confirmed', 'possible', 'different') or not row['evidence']:
            raise Invalid(f'{where}: set status confirmed/possible/different and supply evidence')
        pair = tuple(sorted((a, b)))
        if pair in seen:
            raise Invalid(f'{where}: duplicate relationship {a}, {b}; keep one current assessment')
        seen.add(pair)
        joins.append(row)
    return sherds, joins

def link_components(sherds, joins):
    parent = {sid: sid for sid in sherds}
    def root(sid):
        while sid != parent[sid]:
            parent[sid] = parent[parent[sid]]
            sid = parent[sid]
        return sid
    for edge in joins:
        if edge['status'] == 'confirmed':
            left, right = sorted((root(edge['left']), root(edge['right'])))
            parent[right] = left
    components = defaultdict(list)
    for sid in sorted(parent):
        components[root(sid)].append(sid)
    membership = {sid: root(sid) for sid in parent}
    for edge in joins:
        if edge['status'] == 'different' and membership[edge['left']] == membership[edge['right']]:
            raise Invalid(f"contradictory evidence: {edge['left']}, {edge['right']} are confirmed connected and marked different")
    for key, members in components.items():
        total = sum(Decimal(sherds[s]['rim_percent'] or 0) for s in members)
        if total > 100:
            raise Invalid(f'component {key} ({", ".join(members)}): {total}% exceeds one rim; recheck measurements or links')
    return membership, components

def as_list(values):
    return json.dumps(sorted(set(values)), ensure_ascii=False)

def metrics(sherds, membership, ids):
    rows = [sherds[s] for s in ids]
    rims = [r for r in rows if r['part'] == 'rim']
    measured = [Decimal(r['rim_percent']) for r in rims if r['rim_percent'] != '']
    pct = sum(measured, Decimal(0))
    return dict(sherds=len(rows), rims=len(rims), measured=len(measured),
                unmeasured_rims=len(rims)-len(measured), non_rims=len(rows)-len(rims),
                coverage_percent=f'{100*len(measured)/len(rims):.2f}' if rims else '',
                sum_rim_percent=format(pct, 'f') if measured else '',
                eve=format(pct/100, 'f') if measured else '',
                maximum_vessels=len({membership[s] for s in ids}))

def write_table(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def audit_group_membership(sherds, joins, membership, components, dimensions):
    """Trace each local appearance back to one global component and its boundary links."""
    group_of = {sid: tuple(row[field] for field in dimensions) for sid, row in sherds.items()}
    boundary = defaultdict(list)
    for link in joins:
        left, right = link['left'], link['right']
        if link['status'] != 'confirmed' or group_of[left] == group_of[right]:
            continue
        pair = sorted((left, right))
        for sid in (left, right):
            boundary[membership[sid], group_of[sid]].append(pair)
    rows = []
    shared = 0
    for component, ids in sorted(components.items()):
        parts = defaultdict(list)
        for sid in ids:
            parts[group_of[sid]].append(sid)
        shared += int(len(parts) > 1)
        for group, members in sorted(parts.items()):
            values = metrics(sherds, membership, members)
            rows.append(dict(**dict(zip(dimensions, group)), component=component,
                             group_members=as_list(members), groups_touched=len(parts),
                             measured=values['measured'], unmeasured_rims=values['unmeasured_rims'],
                             local_eve=values['eve'],
                             confirmed_boundary_pairs=json.dumps(sorted(boundary[component, group]),
                                                                 ensure_ascii=False)))
    summary = dict(sum_of_local_maxima=len(rows), global_maximum=len(components),
                   repeated_group_appearances=len(rows)-len(components),
                   components_in_multiple_groups=shared)
    return rows, summary

def export(source, destination, dimensions):
    if destination.exists():
        raise Invalid(f'{destination}: output exists; choose a new directory')
    files = [source/'sherds.csv', source/'joins.csv']
    scope_path = source/'scope.txt'
    if scope_path.exists():
        files.append(scope_path)
    def hashes():
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    before = hashes()
    sample_scope = (scope_path.read_text(encoding="utf-8").strip() if scope_path in files
                    else "All rows in the supplied sherd register; parent assemblage and selection unspecified.")
    if not sample_scope:
        raise Invalid("scope.txt: describe the input register and its selection")
    sherds, joins = load(source)
    membership, components = link_components(sherds, joins)
    total = metrics(sherds, membership, sherds)
    groups = defaultdict(list)
    for sid, row in sherds.items():
        groups[tuple(row[k] for k in dimensions)].append(sid)
    if before != hashes():
        raise Invalid('inputs changed during reading; retry with a stable copy')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        out = Path(scratch)/'report'
        out.mkdir()
        write_table(out/'groups.csv', [*dimensions, *total], (
            {**dict(zip(dimensions, key)), **metrics(sherds, membership, ids)}
            for key, ids in sorted(groups.items())))
        write_table(out/'sherds.csv', [*SHERDS, 'component', 'measurement_status'], (
            dict(**sherds[s], component=membership[s], measurement_status=(
                'non_rim' if sherds[s]['part'] != 'rim' else
                'unmeasured' if sherds[s]['rim_percent'] == '' else 'measured'))
            for s in sorted(sherds)))
        write_table(out/'joins.csv', [*JOINS, 'cross_context'], (
            dict(**r, cross_context=int(sherds[r['left']]['context'] != sherds[r['right']]['context']))
            for r in joins))
        units = []
        crossing = []
        for key, ids in sorted(components.items()):
            contexts = {sherds[s]['context'] for s in ids}
            fabrics = {sherds[s]['fabric'] for s in ids}
            unit = dict(component=key, members=as_list(ids), contexts=as_list(contexts),
                        fabrics=as_list(fabrics), fabric_review=int(len(fabrics)>1),
                        eve=metrics(sherds, membership, ids)['eve'])
            units.append(unit)
            if len(contexts) > 1:
                crossing.append(unit)
        write_table(out/'components.csv', units[0].keys(), units)
        write_table(out/'cross-context.csv', units[0].keys(), crossing)
        audit_rows, audit_summary = audit_group_membership(sherds, joins, membership, components, dimensions)
        write_table(out/'component-groups.csv', audit_rows[0].keys(), audit_rows)
        manifest = dict(format_version=3, grouping_audit=audit_summary, sample_scope=sample_scope, grouped_by=dimensions, whole_register=total,
                        cross_context_components=len(crossing), hashes_sha256=before, scope=SCOPE,
                        coverage='Measured rim rows / all rim rows. Empty result means no denominator.',
                        eve='Sum of measured rim percentages / 100. Empty means no measurement.')
        (out/'report.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        out.rename(destination)
    return manifest

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('register', type=Path, help='folder with sherds.csv and joins.csv')
    parser.add_argument('output', type=Path, help='new output directory')
    parser.add_argument('--by', default='context,fabric', help='comma-separated context,fabric,form')
    args = parser.parse_args()
    dims = args.by.split(',')
    if len(set(dims)) != len(dims) or any(d not in DIMENSIONS for d in dims):
        parser.error('--by expects unique dimensions from context,fabric,form')
    try:
        report = export(args.register, args.output, dims)
    except (ValueError, OSError, csv.Error) as e:
        parser.exit(2, f'rim: {e}\n')
    summary = report['whole_register']
    print(f"{summary['sherds']} sherds | {summary['measured']}/{summary['rims']} rims measured | "
          f"EVE {summary['eve'] or 'unmeasured'} | maximum vessels {summary['maximum_vessels']}\n"
          f"{report['cross_context_components']} cross-context components | {args.output}")

if __name__ == '__main__':
    main()
