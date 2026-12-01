#!/usr/bin/env python3
"""Audit placed triangle meshes in a 3MF Core package against a rectangular bed."""
import argparse
import json
import math
import sys
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

CORE = '{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
RELS = '{http://schemas.openxmlformats.org/package/2006/relationships}'
START = 'http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel'
UNITS = {'micron': .001, 'millimeter': 1, 'centimeter': 10, 'inch': 25.4, 'foot': 304.8, 'meter': 1000}
IDENTITY = (1.,0.,0., 0.,1.,0., 0.,0.,1., 0.,0.,0.)
AXES = 'xyz'


class AuditError(ValueError):
    """The input cannot produce a complete placement verdict."""


class CoreXML(ET.TreeBuilder):
    def doctype(self, name, public_id, system_id):
        raise AuditError('DTD declarations are unsupported in 3MF XML')


def read_xml(archive, part):
    if part not in archive.namelist():
        raise AuditError(f'missing package part {part}')
    if archive.getinfo(part).file_size > 32 * 1024 * 1024:
        raise AuditError(f'{part} exceeds the 32 MiB part limit')
    parser = ET.XMLParser(target=CoreXML())
    return ET.fromstring(archive.read(part), parser=parser)


def root_model(archive):
    names = archive.namelist()
    if len(names) != len(set(names)):
        raise AuditError('duplicate package part names')
    rels = read_xml(archive, '_rels/.rels')
    links = [r for r in rels.findall(RELS+'Relationship') if r.get('Type') == START]
    if len(links) != 1 or links[0].get('TargetMode', 'Internal') != 'Internal':
        raise AuditError('expected one internal root 3D model relationship')
    target = urlsplit(links[0].get('Target', ''))
    path = unquote(target.path).removeprefix('/')
    if target.scheme or target.netloc or target.query or target.fragment or any(
        p in ('', '.', '..') for p in path.split('/')
    ) or '\\' in path:
        raise AuditError('unsupported model part URI')
    return path, read_xml(archive, path)


def finite(value):
    if not math.isfinite(value):
        raise AuditError('all coordinates, transforms, and limits must be finite')
    return value


def numbers(seq):
    return tuple(finite(float(value)) for value in seq)


def transform(edge):
    text = edge.get('transform')
    if text is None:
        return IDENTITY
    matrix = numbers(text.split())
    if len(matrix) != 12:
        raise AuditError('a transform needs 12 numbers')
    return matrix


def compose(child, parent):
    """Row-vector affine: first child, then parent."""
    result = []
    for row in range(4):
        for col in range(3):
            value = sum(child[row*3+k] * parent[k*3+col] for k in range(3))
            if row == 3:
                value += parent[9+col]
            result.append(finite(value))
    return tuple(result)


def indexed_vertices(mesh):
    vertices = [numbers(v.attrib[a] for a in AXES) for v in mesh.findall(CORE+'vertices/'+CORE+'vertex')]
    referenced = set()
    for tri in mesh.findall(CORE+'triangles/'+CORE+'triangle'):
        for key in ('v1','v2','v3'):
            index = int(tri.attrib[key])
            if not 0 <= index < len(vertices):
                raise AuditError(f'triangle vertex index {index} out of range')
            referenced.add(index)
    if not referenced:
        raise AuditError('mesh has no triangle vertices')
    return [(i, vertices[i]) for i in sorted(referenced)]


def measure(points, matrix, scale, low, high, tolerance):
    mins = [math.inf]*3
    maxs = [-math.inf]*3
    lows = [None]*3
    highs = [None]*3
    for index, (x,y,z) in points:
        world = [finite(scale*(x*matrix[i] + y*matrix[i+3] + z*matrix[i+6] + matrix[i+9])) for i in range(3)]
        for i, coord in enumerate(world):
            if coord < mins[i]:
                mins[i], lows[i] = coord, (index,world)
            if coord > maxs[i]:
                maxs[i], highs[i] = coord, (index,world)
    violations = []
    for i, axis in enumerate(AXES):
        for face, excess, witness in [('min', low[i]-mins[i], lows[i]), ('max', maxs[i]-high[i], highs[i])]:
            # Compare to the inclusive expanded face. Subtracting two large,
            # near-equal coordinates first can spuriously exceed a decimal tolerance.
            outside = mins[i] < low[i]-tolerance if face == 'min' else maxs[i] > high[i]+tolerance
            if outside:
                finite(excess)
                violations.append({'face':f'{axis}_{face}', 'excess_mm':excess, 'vertex':witness[0], 'world_mm':witness[1]})
    return {'bounds_mm':[mins,maxs], 'size_mm':[finite(b-a) for a,b in zip(mins,maxs)],
            'extreme_vertices':{'min':[v[0] for v in lows], 'max':[v[0] for v in highs]},
            'vertices_used':len(points), 'violations':violations}


def rigid_placement(instances, low, high):
    """Solve all six nominal inequalities for one shared XYZ translation."""
    minima = [min(item['bounds_mm'][0][i] for item in instances) for i in range(3)]
    maxima = [max(item['bounds_mm'][1][i] for item in instances) for i in range(3)]
    intervals = [[finite(lo-a), finite(hi-b)] for lo,hi,a,b in zip(low,high,minima,maxima)]
    blocked = [axis for axis,(a,b) in zip(AXES,intervals) if a>b]
    closest = None if blocked else [max(a,min(0.,b)) for a,b in intervals]
    return {'bounds_mm':[minima,maxima], 'shift_interval_mm':intervals,
            'blocked_axes':blocked, 'nearest_shift_mm':closest}


def audit(file, bed, tolerance):
    low, high = numbers(bed[:3]), numbers(bed[3:])
    if any(a>=b for a,b in zip(low,high)) or finite(tolerance)<0:
        raise AuditError('bed maxima must exceed minima and tolerance must be nonnegative')
    with zipfile.ZipFile(file) as archive:
        part, root = root_model(archive)
    if root.tag != CORE+'model':
        raise AuditError('expected a 3MF Core 2015/02 model')
    if root.get('requiredextensions', '').strip():
        raise AuditError('unsupported required extension: '+root.get('requiredextensions'))
    unit = root.get('unit', 'millimeter')
    if unit not in UNITS:
        raise AuditError(f'unknown length unit {unit}')
    objects = {}
    for obj in root.findall(CORE+'resources/'+CORE+'object'):
        oid = int(obj.attrib['id'])
        if oid <= 0 or oid in objects:
            raise AuditError(f'invalid or duplicate object ID {oid}')
        objects[oid] = obj

    instances = []
    cache = {}
    nodes = 0
    point_count = 0
    def visit(edge, parent_matrix, parent_path, ordinal, ancestry):
        nonlocal nodes, point_count
        nodes += 1
        if nodes > 30000 or len(ancestry)>128:
            raise AuditError('component graph exceeds audit limits')
        if any(k.endswith('}path') for k in edge.attrib):
            raise AuditError('cross-part model references require a production extension reader')
        oid = int(edge.attrib['objectid'])
        kind = 'component' if ancestry else 'build'
        path = f'{parent_path}{kind}[{ordinal}]#{oid}'
        if oid not in objects:
            raise AuditError(f'{path}: unknown object')
        if oid in ancestry:
            raise AuditError(f'{path}: component cycle')
        matrix = compose(transform(edge), parent_matrix)
        obj = objects[oid]
        mesh = obj.find(CORE+'mesh')
        components = obj.find(CORE+'components')
        if (mesh is None) == (components is None):
            raise AuditError(f'{path}: expected either mesh or components')
        if mesh is not None:
            if obj.get('type', 'model') not in {'model', 'solidsupport', 'support', 'surface'}:
                raise AuditError(f"{path}: cannot manufacture mesh of type {obj.get('type')!r}")
            if oid not in cache:
                cache[oid] = indexed_vertices(mesh)
            points = cache[oid]
            point_count += len(points)
            if point_count > 10_000_000:
                raise AuditError('expanded geometry exceeds 10 million referenced vertices')
            item = measure(points, matrix, UNITS[unit], low, high, tolerance)
            instances.append({'path':path, 'object_id':oid, 'name':obj.get('name',''), **item})
            return
        children = components.findall(CORE+'component')
        if not children:
            raise AuditError(f'{path}: empty components')
        for i, child in enumerate(children, 1):
            visit(child, matrix, path+'/', i, ancestry+(oid,))

    build = root.findall(CORE+'build/'+CORE+'item')
    if not build:
        raise AuditError('root model has no build items')
    placements = []
    for ordinal, edge in enumerate(build, 1):
        before = len(instances)
        visit(edge, IDENTITY, '', ordinal, ())
        placements.append({'build_index':ordinal, **rigid_placement(instances[before:], low, high)})
    outside = sum(bool(item['violations']) for item in instances)
    return {'schema':1, 'model_part':part, 'source_unit':unit, 'bed_mm':[low, high],
            'tolerance_mm':tolerance, 'status':'outside' if outside else 'fits',
            'build_items':len(build), 'outside_instances':outside, 'instances':instances,
            'placement':{'whole_build':rigid_placement(instances,low,high), 'build_items':placements}}


def vector(coords):
    return '(' + ', '.join(f'{n:.12g}' for n in coords) + ')'


def readable(report):
    lines = [f"{report['status'].upper()} | {report['outside_instances']} of {len(report['instances'])} mesh instances outside | units mm"]
    for item in report['instances']:
        lo, hi = item['bounds_mm']
        lines.append(f"{item['path']} {item['name']}  {vector(lo)} .. {vector(hi)}  size {vector(item['size_mm'])}")
        for fault in item['violations']:
            lines.append(f"  {fault['face']} exceeds by {fault['excess_mm']:.9g} mm at vertex {fault['vertex']} {vector(fault['world_mm'])}")
    placement = report['placement']
    groups = [('Whole build', placement['whole_build'])]
    if placement['whole_build']['blocked_axes']:
        groups += [(f"Build item {p['build_index']}",p) for p in placement['build_items']]
    for label, plan in groups:
        if plan['blocked_axes']:
            lines.append(f"{label}: no rigid translation fits nominal bounds along {', '.join(plan['blocked_axes'])}")
        else:
            lines.append(f"{label}: nearest translation to nominal bounds {vector(plan['nearest_shift_mm'])} mm")
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('model', type=Path)
    ap.add_argument('--bed', required=True, nargs=6, type=float, metavar=('XMIN','YMIN','ZMIN','XMAX','YMAX','ZMAX'), help='device bounds in millimetres')
    ap.add_argument('--tolerance', type=float, default=0.0000001, help='boundary tolerance in mm (default 1e-7)')
    ap.add_argument('--json', action='store_true', help='write a structured report to stdout')
    args = ap.parse_args()
    try:
        result = audit(args.model, args.bed, args.tolerance)
        output = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) if args.json else readable(result)
    except (OSError, ValueError, LookupError, RuntimeError, ET.ParseError, zipfile.BadZipFile) as exc:
        print(f'tray-survey: {exc}', file=sys.stderr)
        return 2
    print(output)
    return int(result['status']=='outside')


if __name__=='__main__':
    sys.exit(main())
