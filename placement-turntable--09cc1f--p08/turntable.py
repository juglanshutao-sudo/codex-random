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


def run(source, config_path, destination):
    cfg = load_config(config_path)
    results = [convert(row, cfg) for row in read_rows(source)]
    traces = [trace for _, trace in results]
    report = dict(config=cfg, steps=STEPS, placements=traces,
                  unmatched_reference_rules=sorted(cfg['reference_offsets_deg'].keys() -
                                                   {t['reference'] for t in traces}),
                  unmatched_package_rules=sorted(cfg['package_offsets_deg'].keys() -
                                                 {t['package'] for t in traces}))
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
    args = parser.parse_args()
    try:
        run(args.positions, args.config, args.out)
    except (ValueError, OSError, csv.Error) as err:
        parser.exit(2, f'placement error: {err}\n')


if __name__ == '__main__':
    main()
