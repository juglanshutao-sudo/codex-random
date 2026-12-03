#!/usr/bin/env python3
"""Convert KiCad position CSV into placement CPL and an auditable trace."""
import argparse
import csv
import json
import math
import sys
import tempfile
from pathlib import Path

REQUIRED = {'Ref', 'Package', 'PosX', 'PosY', 'Rot', 'Side'}
COLUMNS = ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation']
STEPS = [
    'Scale native coordinates to mm and undo declared bottom X negation.',
    'Subtract target origin in board-top axes, then reflect X for bottom component-view positions if selected.',
    'Resolve native board-top angle into component-face vector (bottom reverses angle handedness).',
    'Apply reference or package CCW offset in component-face axes.',
    'Express corrected vector in requested angle view and normalize CCW degrees.',
]


def finite(value, where):
    if isinstance(value, bool):
        raise ValueError(f'{where}: expected a finite number')
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f'{where}: expected a finite number') from None
    if not math.isfinite(number):
        raise ValueError(f'{where}: expected a finite number')
    return number


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key: {key}')
        result[key] = value
    return result


def load_config(path):
    cfg = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_keys)
    keys = {'input_units', 'bottom_negate_x', 'origin_mm', 'position_view', 'angle_view',
            'reference_offsets_deg', 'package_offsets_deg'}
    if not isinstance(cfg, dict) or cfg.keys() != keys:
        raise ValueError(f'config requires exactly {", ".join(sorted(keys))}')
    if cfg['input_units'] not in ('mm', 'in') or type(cfg['bottom_negate_x']) is not bool:
        raise ValueError('declare input_units (mm/in) and boolean bottom_negate_x')
    for key in ('position_view', 'angle_view'):
        if cfg[key] not in ('top', 'component'):
            raise ValueError(f'{key}: choose top or component')
    if not isinstance(cfg['origin_mm'], list) or len(cfg['origin_mm']) != 2:
        raise ValueError('origin_mm must be [x, y] in board-top mm')
    cfg['origin_mm'] = [finite(v, 'origin_mm') for v in cfg['origin_mm']]
    for key in ('reference_offsets_deg', 'package_offsets_deg'):
        rules = cfg[key]
        if not isinstance(rules, dict):
            raise ValueError(f'{key}: expected a mapping')
        for name in rules:
            if not name or name.strip() != name:
                raise ValueError(f'{key}: empty or untrimmed key')
            rules[name] = finite(rules[name], key)
    return cfg


def read_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        header = reader.fieldnames or []
        if len(set(header)) != len(header) or not REQUIRED.issubset(header):
            raise ValueError('CSV requires unique headers including ' + ', '.join(sorted(REQUIRED)))
        refs = set()
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f'line {reader.line_num}: wrong field count')
            ref = row['Ref'].strip()
            if not ref or ref.casefold() in refs:
                raise ValueError(f'line {reader.line_num}: empty or duplicate reference {ref!r}')
            refs.add(ref.casefold())
            package = row['Package'].strip()
            side = row['Side'].strip().lower()
            if not package or side not in ('top', 'bottom'):
                raise ValueError(f'{ref}: expected a package and top/bottom side')
            yield ref, package, side, [finite(row[k], f'{ref} {k}') for k in ('PosX', 'PosY', 'Rot')]
        if not refs:
            raise ValueError('CSV contains no placements')


def convert(row, cfg):
    ref, package, side, raw = row
    bottom = side == 'bottom'
    scale = 25.4 if cfg['input_units'] == 'in' else 1.0
    x = raw[0] * scale * (-1 if bottom and cfg['bottom_negate_x'] else 1)
    y = raw[1] * scale
    tx = (x - cfg['origin_mm'][0]) * (-1 if bottom and cfg['position_view'] == 'component' else 1)
    ty = y - cfg['origin_mm'][1]
    for v in (x, y, tx, ty):
        finite(v, f'{ref} transformed coordinate')
    ref_rules, pkg_rules = cfg['reference_offsets_deg'], cfg['package_offsets_deg']
    if ref in ref_rules:
        rule, key, offset = 'reference', ref, ref_rules[ref]
    elif package in pkg_rules:
        rule, key, offset = 'package', package, pkg_rules[package]
    else:
        rule, key, offset = 'none', None, 0
    angle = math.radians(raw[2] % 360)
    ux, uy = math.cos(angle), math.sin(angle) * (-1 if bottom else 1)
    delta = math.radians(offset % 360)
    vx = ux * math.cos(delta) - uy * math.sin(delta)
    vy = ux * math.sin(delta) + uy * math.cos(delta)
    target_y = -vy if bottom and cfg['angle_view'] == 'top' else vy
    degrees = round(math.degrees(math.atan2(target_y, vx)) % 360, 6) % 360
    output = dict(zip(COLUMNS, [ref, f'{round(tx, 6) + 0.:.6f}', f'{round(ty, 6) + 0.:.6f}',
                                side.title(), f'{degrees:.6f}']))
    trace = dict(reference=ref, package=package, side=side, raw_x_y_rot=raw,
                 board_top_mm=[x, y], component_vector=[ux, uy], rule_type=rule,
                 rule_key=key, offset_deg=offset, corrected_component_vector=[vx, vy], cpl=output)
    return output, trace


def check_unused(report, destination, allowed):
    blocked = []
    for kind in ('reference', 'package'):
        missing = report[f'unmatched_{kind}_rules']
        for key in missing:
            accepted = key in allowed[kind]
            note = ' (allowed on this board)' if accepted else ''
            print(f'warning: unused {kind} rule {key!r}{note}', file=sys.stderr)
            if not accepted:
                blocked.append(f'{kind} {key!r}')
    if blocked and destination is not None:
        raise ValueError('unmatched rules block delivery: ' + ', '.join(blocked) +
                         '; correct the keys or acknowledge individual shared rules with '
                         '--allow-unused-reference NAME / --allow-unused-package NAME')
    if any(allowed.values()):
        report['allowed_unused'] = {kind: sorted(names) for kind, names in allowed.items()}


def verify_checkpoints(path, results):
    spec = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_keys)
    fields = {'source', 'position_tolerance_mm', 'angle_tolerance_deg', 'checkpoints'}
    if not isinstance(spec, dict) or spec.keys() != fields:
        raise ValueError(f'checkpoint file requires {", ".join(sorted(fields))}')
    if not isinstance(spec['source'], str) or not spec['source'].strip():
        raise ValueError('checkpoint source must identify the independent reference')
    pos_tol = finite(spec['position_tolerance_mm'], 'position_tolerance_mm')
    angle_tol = finite(spec['angle_tolerance_deg'], 'angle_tolerance_deg')
    points = spec['checkpoints']
    if pos_tol < 0 or not 0 <= angle_tol <= 180:
        raise ValueError('checkpoint tolerances require distance >= 0 and angle in [0, 180]')
    if not isinstance(points, list) or not points:
        raise ValueError('expected at least one checkpoint')
    actual = {row['Designator']: row for row, _ in results}
    seen = set()
    checks = []
    failures = []
    for point in points:
        if not isinstance(point, dict) or point.keys() != {'ref', 'x_mm', 'y_mm', 'layer', 'angle_deg'}:
            raise ValueError('checkpoint requires ref, x_mm, y_mm, layer, angle_deg')
        ref = point['ref']
        if not isinstance(ref, str) or not ref or ref.strip() != ref or ref.casefold() in seen:
            raise ValueError(f'invalid or duplicate checkpoint reference {ref!r}')
        seen.add(ref.casefold())
        if point['layer'] not in ('Top', 'Bottom'):
            raise ValueError(f'{ref}: checkpoint layer must be Top or Bottom')
        x, y, a = [finite(point[key], f'{ref} {key}') for key in ('x_mm', 'y_mm', 'angle_deg')]
        if ref not in actual:
            failures.append(f'{ref}: absent from CPL')
            continue
        row = actual[ref]
        dx, dy = float(row['Mid X']) - x, float(row['Mid Y']) - y
        distance = finite(math.hypot(dx, dy), f'{ref} checkpoint distance')
        delta = math.remainder(float(row['Rotation']) - a % 360, 360)
        if row['Layer'] != point['layer'] or distance > pos_tol or abs(delta) > angle_tol:
            failures.append(f"{ref}: layer {row['Layer']} (expected {point['layer']}), "
                            f"distance {distance:.9g} mm (limit {pos_tol:g}), "
                            f"angle delta {delta:+.9g} deg (limit {angle_tol:g})")
        checks.append(dict(expected=point, actual=row, delta_x_mm=dx, delta_y_mm=dy,
                           distance_mm=distance, signed_angle_delta_deg=delta))
    if failures:
        raise ValueError('checkpoint verification failed:\n' + '\n'.join(failures))
    return dict(source=spec['source'], position_tolerance_mm=pos_tol,
                angle_tolerance_deg=angle_tol, checks=checks)


def run(source, config_path, destination, allowed, checkpoints):
    cfg = load_config(config_path)
    results = [convert(row, cfg) for row in read_rows(source)]
    traces = [trace for _, trace in results]
    report = dict(config=cfg, steps=STEPS, placements=traces,
                  unmatched_reference_rules=sorted(cfg['reference_offsets_deg'].keys() -
                                                   {t['reference'] for t in traces}),
                  unmatched_package_rules=sorted(cfg['package_offsets_deg'].keys() -
                                                 {t['package'] for t in traces}))
    check_unused(report, destination, allowed)
    if checkpoints is not None:
        report['verification'] = verify_checkpoints(checkpoints, results)
        print(f"{len(report['verification']['checks'])} checkpoints passed", file=sys.stderr)
    if destination is None:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    if destination.exists() or destination.is_symlink():
        raise ValueError(f'output already exists: {destination}')
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        bundle = Path(tmp) / 'placement'
        bundle.mkdir()
        with (bundle / 'cpl.csv').open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, COLUMNS, lineterminator='\n')
            writer.writeheader()
            writer.writerows(row for row, _ in results)
        (bundle / 'trace.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        bundle.rename(destination)
    print(f'{len(results)} placements written to {destination}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('positions', type=Path)
    parser.add_argument('config', type=Path)
    parser.add_argument('--out', type=Path, help='new directory for cpl.csv and trace.json; omit for preview')
    for kind in ('reference', 'package'):
        parser.add_argument(f'--allow-unused-{kind}', action='append', default=[], metavar='NAME',
                            help=f'acknowledge this exact unused shared {kind} rule (repeatable)')
    parser.add_argument('--checkpoints', type=Path, metavar='JSON',
                        help='verify final CPL against independent placement checkpoints before publishing')
    args = parser.parse_args()
    try:
        run(args.positions, args.config, args.out,
            {'reference': set(args.allow_unused_reference), 'package': set(args.allow_unused_package)},
            args.checkpoints)
    except (ValueError, OSError, csv.Error) as err:
        parser.exit(2, f'placement error: {err}\n')


if __name__ == '__main__':
    main()
