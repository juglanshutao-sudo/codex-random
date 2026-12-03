#!/usr/bin/env python3
"""Inspect OpenType ligature caret declarations and the lookup rules that produce each glyph."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from fontTools.ttLib import TTFont

LIGATURE_TAGS = {'liga', 'rlig', 'clig', 'dlig', 'hlig'}


def sources(font):
    by_glyph = defaultdict(list)
    if 'GSUB' not in font:
        return by_glyph
    gsub = font['GSUB'].table
    features = defaultdict(set)
    for rec in getattr(gsub.FeatureList, 'FeatureRecord', []):
        for index in rec.Feature.LookupListIndex:
            features[index].add(rec.FeatureTag)
    for index, lookup in enumerate(getattr(gsub.LookupList, 'Lookup', [])):
        for sub_index, sub in enumerate(lookup.SubTable):
            kind = lookup.LookupType
            if kind == 7:
                kind, sub = sub.ExtensionLookupType, sub.ExtSubTable
            if kind != 4:
                continue
            for first, rules in sub.ligatures.items():
                for rule_index, rule in enumerate(rules):
                    by_glyph[rule.LigGlyph].append({
                        'components': [first, *rule.Component], 'lookup': index,
                        'subtable': sub_index, 'rule_in_set': rule_index,
                        'extension': lookup.LookupType == 7,
                        'lookup_flag': lookup.LookupFlag, 'direct_feature_tags': sorted(features[index]),
                    })
    return by_glyph


def variation_reference_status(store, outer, inner):
    if (outer, inner) == (0xFFFF, 0xFFFF):
        return 'no-variation'
    if store is None:
        return 'missing-store'
    if outer >= len(store.VarData) or store.VarData[outer] is None:
        return 'outer-out-of-range'
    if inner >= len(store.VarData[outer].Item):
        return 'inner-out-of-range'
    return 'valid'


def read_caret(value, name, font):
    fmt = value.Format
    result = {'format': fmt}
    if fmt in (1, 3):
        result['design_coordinate'] = value.Coordinate
    if fmt == 2:
        idx = value.CaretValuePoint
        result['point_index'] = idx
        result['outline_status'] = 'outline-unavailable'
        if 'glyf' in font:
            coords, _, _ = font['glyf'][name].getCoordinates(font['glyf'])
            if 0 <= idx < len(coords):
                result.update(outline_status='unhinted-default', outline_xy=list(coords[idx]))
            else:
                result['outline_status'] = 'invalid-index'
    if fmt == 3:
        d = value.DeviceTable
        if d is None:
            result['adjustment'] = {'kind': 'none'}
        elif d.DeltaFormat == 0x8000:
            store = getattr(font['GDEF'].table, 'VarStore', None)
            status = variation_reference_status(store, d.StartSize, d.EndSize)
            result['adjustment'] = {'kind': 'variation-index', 'outer': d.StartSize,
                                    'inner': d.EndSize, 'status': status}
        elif d.DeltaFormat in (1, 2, 3):
            result['adjustment'] = {'kind': 'device', 'ppem_start': d.StartSize, 'ppem_end': d.EndSize,
                                    'pixel_deltas': list(d.DeltaValue)}
        else:
            raise ValueError(f'{name}: unknown Device DeltaFormat {d.DeltaFormat}')
    if fmt not in (1, 2, 3):
        raise ValueError(f'{name}: unknown CaretValue format {fmt}')
    return result


def classify(coverage_index, values, rules):
    sequences = {tuple(rule['components']) for rule in rules}
    counts = sorted({len(seq) - 1 for seq in sequences})
    issues = []
    if coverage_index is None or not values:
        issues.append('missing-carets')
    if not sequences:
        issues.append('unknown-source')
    if len(sequences) > 1:
        issues.append('multiple-sources')
    if len(counts) > 1:
        issues.append('ambiguous-count')
    if values and counts and len(values) not in counts:
        issues.append('count-mismatch')
    if any(v.get('outline_status') == 'invalid-index' for v in values):
        issues.append('invalid-point')
    if any(v.get('adjustment', {}).get('status') in
           {'missing-store', 'outer-out-of-range', 'inner-out-of-range'} for v in values):
        issues.append('invalid-variation-reference')
    if all(v['format'] == 1 for v in values):
        coords = [v['design_coordinate'] for v in values]
        if any(a >= b for a, b in zip(coords, coords[1:])):
            issues.append('nonincreasing-coordinates')
    return counts, issues


def inspect(font, *, scope):
    gdef = font['GDEF'].table if 'GDEF' in font else None
    lig_list = getattr(gdef, 'LigCaretList', None)
    classes = getattr(getattr(gdef, 'GlyphClassDef', None), 'classDefs', {})
    raw = {}
    if lig_list is not None:
        names = lig_list.Coverage.glyphs
        if len(names) != len(lig_list.LigGlyph) or len(set(names)) != len(names):
            raise ValueError('GDEF coverage and LigGlyph records do not correspond')
        for index, (name, lig) in enumerate(zip(names, lig_list.LigGlyph)):
            raw[name] = index, [read_caret(v, name, font) for v in lig.CaretValue]
    by_glyph = sources(font)
    candidates = set(raw) | set(by_glyph) | {name for name, cls in classes.items() if cls == 2}
    rows = []
    for name in sorted(candidates, key=font.getGlyphID):
        rules = by_glyph.get(name, [])
        index, values = raw.get(name, (None, []))
        reasons = []
        if index is not None:
            reasons.append('LigCaretList')
        if classes.get(name) == 2:
            reasons.append('GlyphClassDef=2')
        tags = {tag for rule in rules for tag in rule['direct_feature_tags']}
        reasons.extend(sorted(tags & LIGATURE_TAGS))
        if not reasons and scope == 'ligatures':
            continue
        counts, issues = classify(index, values, rules)
        rows.append({'glyph': name, 'gid': font.getGlyphID(name), 'basis': reasons or ['other-type4'],
                     'gdef_coverage_index': index, 'carets': values, 'sources': rules,
                     'direct_boundary_counts': counts, 'findings': issues})
    return rows, {'has_GDEF': gdef is not None, 'has_LigCaretList': lig_list is not None,
                  'has_GSUB': 'GSUB' in font, 'type4_outputs': len(by_glyph),
                  'GDEF_coverage': len(raw), 'scope': scope, 'scope_rows': len(rows),
                  'other_rows_excluded': len(candidates) - len(rows)}


def label(value):
    fmt = value['format']
    if fmt == 2:
        xy = value.get('outline_xy', value['outline_status'])
        return f"F2 point#{value['point_index']} default={xy}"
    desc = f"F{fmt} {value['design_coordinate']} du"
    if fmt == 3:
        desc += ' ' + json.dumps(value['adjustment'], separators=(',', ':'))
    return desc


def render(data):
    meta = data['font']
    summary = data['summary']
    lines = [f"{meta['name']}  /  {meta['file']}  /  {meta['units_per_em']} units/em",
             f"SHA-256 {meta['sha256']}   face {meta['face']}",
             f"GDEF coverage {summary['GDEF_coverage']}   direct GSUB outputs {summary['type4_outputs']}   "
             f"{summary['scope']} scope {summary['scope_rows']}   shown {len(data['rows'])}"]
    if 'harfbuzz' in data:
        hb = data['harfbuzz']
        lines.append(f"HarfBuzz {hb['version']}   {hb['direction']}   scale {hb['scale']}   axes {hb['axes']}")
    for r in data['rows']:
        issues = ', '.join(r['findings']) or 'aligned'
        lines.extend(['', f"{r['glyph']}  gid {r['gid']}  [{issues}]",
                      f"  Evidence  {', '.join(r['basis'])}",
                      f"  GDEF      coverage {r['gdef_coverage_index']}  |  " +
                      ('  /  '.join(label(v) for v in r['carets']) or '(no internal carets)')])
        for s in r['sources']:
            tags = ','.join(s['direct_feature_tags']) or 'no direct feature'
            path = f"L{s['lookup']}/S{s['subtable']}/R{s['rule_in_set']}"
            ext = ' ext7→4' if s['extension'] else ' type4'
            lines.append(f"  GSUB      {path}{ext} {tags}  |  " + ' + '.join(s['components']))
        if 'harfbuzz' in r:
            result = r['harfbuzz']
            lines.append(f"  HarfBuzz  {result['positions']} du  |  {result['comparison']}")
        if not r['sources']:
            lines.append('  GSUB      no direct type4 source')
    return '\n'.join(lines) + '\n'


def write_output(text, target, source):
    if not target:
        sys.stdout.write(text)
        return
    if target.resolve() == source.resolve() or (target.exists() and target.samefile(source)):
        raise ValueError('output would overwrite the input font')
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=target.parent, delete=False) as output:
        temp = Path(output.name)
        try:
            output.write(text)
            output.close()
            os.replace(temp, target)
        finally:
            temp.unlink(missing_ok=True)


def design_axes(font, entries):
    axes = {axis.axisTag: axis for axis in font['fvar'].axes} if 'fvar' in font else {}
    values = {tag: axis.defaultValue for tag, axis in axes.items()}
    seen = set()
    for entry in entries:
        tag, sep, raw = entry.partition('=')
        if not sep or tag not in axes:
            raise ValueError(f'unknown axis or invalid TAG=value: {entry!r}; available: {list(axes)}')
        if tag in seen:
            raise ValueError(f'repeated axis: {tag!r}')
        value = float(raw)
        axis = axes[tag]
        if not math.isfinite(value) or not axis.minValue <= value <= axis.maxValue:
            raise ValueError(f'{tag} outside [{axis.minValue}, {axis.maxValue}]')
        values[tag] = value
        seen.add(tag)
    return values


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('font', type=Path)
    p.add_argument('--face', type=int, default=0, help='zero-based TTC/OTC face (default 0)')
    p.add_argument('--scope', choices=['ligatures', 'all'], default='ligatures',
                   help='all also includes type 4 compositions without a ligature feature or GDEF evidence')
    p.add_argument('--glyph', help='exact glyph name in the selected scope')
    p.add_argument('--findings-only', action='store_true', help='only records with one or more findings')
    p.add_argument('--harfbuzz', choices=['ltr', 'rtl', 'ttb', 'btt'],
                   help='ask the local HarfBuzz library for unshaped carets in this direction')
    p.add_argument('--axis', action='append', default=[], metavar='TAG=VALUE',
                   help='HarfBuzz user-space variation coordinate; repeatable (other axes use defaults)')
    p.add_argument('--format', choices=['text', 'json'], default='text')
    p.add_argument('-o', '--output', type=Path, help='save a UTF-8 report (default stdout)')
    args = p.parse_args()
    try:
        if args.axis and not args.harfbuzz:
            raise ValueError('--axis requires --harfbuzz DIRECTION')
        blob = args.font.read_bytes()
        if args.face < 0 or (blob[:4] != b'ttcf' and args.face != 0):
            raise ValueError('face index out of range')
        with TTFont(BytesIO(blob), fontNumber=args.face) as font:
            rows, summary = inspect(font, scope=args.scope)
            if args.harfbuzz:
                axes = design_axes(font, args.axis)
                glyph_count = len(font.getGlyphOrder())
            meta = {'file': args.font.name, 'face': args.face, 'sha256': sha256(blob).hexdigest(),
                    'name': (font['name'].getBestFullName() if 'name' in font else None) or args.font.name,
                    'units_per_em': font['head'].unitsPerEm}
        if args.glyph:
            rows = [r for r in rows if r['glyph'] == args.glyph]
            if not rows:
                raise ValueError(f'glyph {args.glyph!r} absent from scope {args.scope!r}')
        runtime = None
        if args.harfbuzz:
            from hb_carets import compare
            runtime = compare(rows, blob, args.face, glyph_count, meta['units_per_em'], args.harfbuzz, axes)
        if args.findings_only:
            rows = [r for r in rows if r['findings']]
        summary['shown_findings'] = dict(sorted(Counter(f for r in rows for f in r['findings']).items()))
        data = {'schema': 1, 'font': meta, 'summary': summary, 'rows': rows}
        if runtime is not None:
            data['harfbuzz'] = runtime
        out = json.dumps(data, ensure_ascii=False, indent=2) + '\n' if args.format == 'json' else render(data)
        write_output(out, args.output, args.font)
    except Exception as exc:
        print(f'caret-folio: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
