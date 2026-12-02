"""网格折边 · OBJ 边与面的离线审计。"""
import argparse
from collections import Counter
import hashlib
import json
from math import isfinite
import os
from pathlib import Path
import re
import sys
import tempfile

from topology import analyze


INDEX = re.compile(r'[+-]?[0-9]+\Z')
DECIMAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?\Z')
ARITIES = {'v': (3, 4, 6, 7, 8), 'vt': (1, 2, 3), 'vn': (3,)}


def records(text):
    parts = []
    start = end = 0
    for end, raw in enumerate(text.splitlines(), 1):
        line = raw.partition('#')[0].strip()
        if not parts:
            start = end
        if line.endswith('\\'):
            parts.append(line[:-1])
            continue
        parts.append(line)
        words = ' '.join(parts).split()
        if words:
            yield start, end, words, False
        parts.clear()
    if parts:
        yield start, end, ' '.join(parts).split(), True


def coordinate(token):
    if not DECIMAL.fullmatch(token):
        raise ValueError(f'坐标数字格式无效 {token!r}')
    value = float(token)
    if not isfinite(value):
        raise ValueError(f'坐标超出有限数值范围 {token!r}')
    return value


def vertex_index(token, pool, kind):
    if not INDEX.fullmatch(token):
        raise ValueError(f'{kind} 索引无效 {token!r}')
    value = int(token)
    resolved = len(pool) + value + 1 if value < 0 else value
    if not 1 <= resolved <= len(pool) or pool[resolved - 1] is None:
        raise ValueError(f'{kind} 索引 {token} 超界或指向无效记录')
    return resolved


def face_vertices(tokens, pools):
    if len(tokens) < 3:
        raise ValueError('面至少需要三个顶点')
    ring = []
    layout = None
    for token in tokens:
        fields = token.split('/')
        if len(fields) > 3 or not fields[-1] or not fields[0]:
            raise ValueError(f'面角格式无效 {token!r}')
        signature = tuple(bool(field) for field in fields)
        if layout is not None and signature != layout:
            raise ValueError(f'同一面的角格式须一致，发现 {token!r}')
        layout = signature
        ring.append(vertex_index(fields[0], pools['v'], 'v'))
        if len(fields) >= 2 and fields[1]:
            vertex_index(fields[1], pools['vt'], 'vt')
        if len(fields) == 3:
            vertex_index(fields[2], pools['vn'], 'vn')
    if len(set(ring)) != len(ring):
        raise ValueError('一个面内重复引用顶点')
    return ring


def parse(text):
    pools = {kind: [] for kind in ARITIES}
    groups, obj = [], ''
    faces, polygons, diagnostics = {}, {}, []
    face_id = 0
    for start, end, words, truncated in records(text):
        kind = words[0] if words else ''
        args = words[1:]
        if kind == 'f':
            face_id += 1
        if kind in pools:
            pools[kind].append(None)  # Keep IDs stable through malformed records.
        try:
            if truncated:
                raise ValueError('文件在续行符之后结束')
            if kind in pools:
                if len(args) not in ARITIES[kind]:
                    raise ValueError(f'{kind} 分量数量无效')
                values = [coordinate(component) for component in args]
                pools[kind][-1] = {'xyz': values[:3], 'line': start} if kind == 'v' else True
            elif kind == 'o':
                obj = ' '.join(args)
            elif kind == 'g':
                groups = args
            elif kind == 'f':
                ring = face_vertices(args, pools)
                polygons[face_id] = ring
                faces[str(face_id)] = {'vertices': ring, 'lines': [start, end],
                                       'object': obj, 'groups': groups}
        except ValueError as error:
            diagnostics.append({'line': start, 'end_line': end,
                                'face': face_id if kind == 'f' else None,
                                'message': str(error)})
    if not polygons:
        diagnostics.append({'line': None, 'end_line': None, 'face': None,
                            'message': '文件中没有可分析的多边面'})
    return pools['v'], faces, polygons, face_id, diagnostics


def audit(raw, name, allow_boundary=False):
    vertices, faces, polygons, nfaces, diagnostics = parse(raw.decode('utf-8-sig'))
    findings = analyze(polygons)
    counts = Counter(edge['kind'] for edge in findings['problem_edges'])
    summary = {'vertex_records': len(vertices), 'face_records': nfaces,
               'faces_analyzed': len(faces), 'edges': findings.pop('edge_count'),
               **{k: counts[k] for k in ('boundary', 'nonmanifold', 'same_direction')},
               'singular_vertices': len(findings['singular_vertices']),
               'duplicate_groups': len(findings['duplicate_faces'])}
    has_findings = (counts['nonmanifold'] or counts['same_direction']
                    or summary['singular_vertices'] or summary['duplicate_groups']
                    or (counts['boundary'] and not allow_boundary))
    status = 'partial' if diagnostics else ('findings' if has_findings else 'pass')
    return {'schema': 'mesh-hem/1', 'source': {'name': name, 'sha256': hashlib.sha256(raw).hexdigest()},
            'allow_boundary': allow_boundary, 'status': status, 'summary': summary,
            'vertices': {str(i): v for i, v in enumerate(vertices, 1) if v is not None},
            'faces': faces, **findings, 'diagnostics': diagnostics}


def show(report):
    counts = report['summary']
    face_ids = report['faces']

    def location(face):
        return f"f{face}@{face_ids[str(face)]['lines'][0]}"

    yield f"{report['source']['name']}  [{report['status']}]"
    yield (f"面 {counts['faces_analyzed']}/{counts['face_records']}  边 {counts['edges']}  "
           f"边界 {counts['boundary']}  非流形边 {counts['nonmanifold']}  "
           f"同向缝 {counts['same_direction']}  非流形顶点 {counts['singular_vertices']}  "
           f"重复面组 {counts['duplicate_groups']}")
    labels = {'boundary': '边界', 'nonmanifold': '非流形', 'same_direction': '同向缝'}
    for e in report['problem_edges']:
        a, b = e['vertices']
        refs = ', '.join(f'{location(f)}({u}→{v})' for f, u, v in e['uses'])
        yield f"  {labels[e['kind']]} v{a}–v{b}  {refs}"
    for index, chain in enumerate(report['boundary_chains'], 1):
        shape = '闭合' if chain['closed'] else '开链'
        yield f"  链 {index} {shape}  " + ' → '.join(map(str, chain['vertices']))
    for v in report['singular_vertices']:
        refs = ' | '.join(','.join(map(location, fan)) for fan in v['fans'])
        yield f"  非流形顶点 v{v['vertex']}  {refs}"
    for group in report['duplicate_faces']:
        yield '  重复面  ' + ', '.join(map(location, group))
    for index, component in enumerate(report['orientation']['components'], 1):
        info = (f"  定向分量 {index}（{len(component['faces'])} 面，"
                f"{component['boundary_edges']} 条边界，"
                f"{len(component['nonmanifold_edges'])} 条非流形隔断）")
        if component['status'] == 'repairable':
            yield info + '  建议翻面 ' + ', '.join(map(location, component['flip_faces']))
        elif component['status'] == 'conflict':
            cycle = component['conflict_cycle']
            route = [location(cycle['faces'][0])]
            for (a, b), f in zip(cycle['edges'], cycle['faces'][1:]):
                route.append(f'—v{a}/v{b}— {location(f)}')
            yield info + '  方向矛盾环 ' + ' '.join(route)
        else:
            yield info + '  共享双面边方向一致'
    for d in report['diagnostics']:
        where = f"行 {d['line']}" if d['line'] else '文件'
        yield f"  {where}  {d['message']}"


def save_json(report, output):
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output.parent,
                                         prefix='.mesh-hem-', delete=False) as stream:
            temp_name = stream.name
            json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write('\n')
        os.replace(temp_name, output)
    finally:
        if temp_name:
            Path(temp_name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('obj', type=Path, help='输入 OBJ（UTF-8）')
    parser.add_argument('-o', '--output', type=Path, help='保存 JSON 结果')
    parser.add_argument('--allow-boundary', action='store_true', help='允许有意保留的开放边界')
    args = parser.parse_args()
    try:
        if args.output and args.output.exists() and args.obj.samefile(args.output):
            raise ValueError('报告与输入指向同一文件，请使用另一个路径')
        report = audit(args.obj.read_bytes(), args.obj.name, args.allow_boundary)
        if args.output:
            save_json(report, args.output)
        for line in show(report):
            print(line)
    except (OSError, ValueError) as error:
        print(f'网格折边：{error}', file=sys.stderr)
        return 2
    return {'pass': 0, 'findings': 1, 'partial': 2}[report['status']]


if __name__ == '__main__':
    raise SystemExit(main())
