#!/usr/bin/env python3
"""Inspect, but never choose between, both NIfTI-1 geometry declarations."""
import argparse
import gzip
import itertools
import json
import math
from pathlib import Path
import struct
import sys
import zlib

CODES = {0: "未声明", 1: "扫描仪解剖空间", 2: "对齐解剖空间", 3: "Talairach", 4: "MNI 152", 5: "其他模板"}
UNITS = {1: ("m", 1000.), 2: ("mm", 1.), 3: ("µm", 0.001)}


class HeaderError(ValueError):
    """Header cannot be inspected as a supported NIfTI-1 geometry."""


def read_fields(path):
    with Path(path).open('rb') as raw_file:
        compressed = raw_file.read(2) == b'\x1f\x8b'
        raw_file.seek(0)
        if compressed:
            with gzip.GzipFile(fileobj=raw_file) as stream:
                header = stream.read(348)
        else:
            header = raw_file.read(348)
    if len(header) != 348:
        raise HeaderError("头部截断，NIfTI-1 固定头需要 348 字节")
    ends = {struct.pack(e+'i', 348): e for e in ('<','>')}
    endian = ends.get(header[:4])
    if endian is None:
        raise HeaderError("sizeof_hdr 不是 348，仅支持 NIfTI-1")
    if header[344:348] != b'n+1\x00':
        raise HeaderError("缺少单文件 n+1 标识，不支持 Analyze、成对文件或其他格式")
    def read(fmt, offset):
        return list(struct.unpack_from(endian+fmt, header, offset))
    dim = read('8h',40)
    if not 3 <= dim[0] <= 7 or any(n < 1 for n in dim[1:dim[0]+1]):
        raise HeaderError("需要 3～7 个正整数维度，前三维为空间轴")
    return dict(endian='little' if endian=='<' else 'big', compressed=compressed,
                dim=dim, pixdim=read('8f',76), xyzt_units=header[123],
                qform_code=read('h',252)[0], sform_code=read('h',254)[0],
                quatern_bcd=read('3f',256), qoffset=read('3f',268),
                srow=[read('4f',o) for o in (280,296,312)])


def qrows(fields):
    qfac, dx, dy, dz = fields['pixdim'][:4]
    b,c,d = fields['quatern_bcd']
    offset = fields['qoffset']
    if not all(math.isfinite(x) for x in (qfac,dx,dy,dz,b,c,d,*offset)):
        raise HeaderError("qform 参数含非有限数")
    if min(dx,dy,dz) <= 0:
        raise HeaderError("qform 体素尺度必须大于零")
    if qfac not in (-1,0,1):
        raise HeaderError("pixdim[0] 应为 −1、0 或 +1")
    squared = b*b+c*c+d*d
    a2 = 1-squared
    threshold = 3 * 2.0**-23  # Three float32 epsilons, as in NIfTI-1 NiBabel.
    if a2 <= -threshold:
        raise HeaderError("四元数向量范数超过单精度舍入容差")
    if abs(a2) < threshold:
        # Near a half turn float32 vector components may round to either side of 1.
        norm = math.sqrt(squared)
        b,c,d = b/norm,c/norm,d/norm
        a = 0.
    else:
        a = math.sqrt(a2)
    rotation = [[a*a+b*b-c*c-d*d, 2*(b*c-a*d), 2*(b*d+a*c)],
                [2*(b*c+a*d), a*a+c*c-b*b-d*d, 2*(c*d-a*b)],
                [2*(b*d-a*c), 2*(c*d+a*b), a*a+d*d-c*c-b*b]]
    scales = (dx,dy,dz*(qfac or 1))
    return [[n*scale for n,scale in zip(row,scales)]+[o] for row,o in zip(rotation,offset)]


def form(fields, kind):
    code = fields[kind+'form_code']
    out = {'code':code, 'space':CODES.get(code,'未识别空间代码'), 'state':'unknown'}
    if not code:
        return out
    if code not in CODES:
        out.update(state='unsupported', reason='未识别该坐标空间代码')
        return out
    try:
        rows = qrows(fields) if kind=='q' else fields['srow']
        if not all(math.isfinite(n) for row in rows for n in row):
            raise HeaderError("仿射矩阵含非有限数")
        axes = [list(col) for col in zip(*(row[:3] for row in rows))]
        lengths = [math.hypot(*col) for col in axes]
        if not all(lengths):
            raise HeaderError("空间基向量长度为零")
        (a,b,c),(d,e,f),(g,h,i) = [[v/l for v in col] for col,l in zip(axes,lengths)]
        orientation = a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)
        if abs(orientation) < 1e-12:
            raise HeaderError("空间基退化或近共面，无法可靠定位")
        out.update(state='active', matrix=rows+[[0.,0.,0.,1.]], basis=axes,
                   axis_lengths=lengths, handedness='right' if orientation>0 else 'left')
    except HeaderError as exc:
        out.update(state='invalid',reason=str(exc))
    return out


def map_voxel(form_info, voxel):
    if form_info['state']!='active':
        return None
    return [sum(a*v for a,v in zip(row[:3],voxel))+row[3] for row in form_info['matrix'][:3]]


def measure(q, s, voxel, mm_factor):
    p = map_voxel(q,voxel)
    t = map_voxel(s,voxel)
    dist = None
    if p is not None and t is not None and mm_factor is not None:
        # Differencing matrix terms preserves small offsets at a large common origin.
        dist = math.hypot(*displacement_terms(q, s, voxel)['total']) * mm_factor
    return dict(ijk=list(voxel), q=p, s=t, distance_mm=dist)


def displacement_terms(q, s, voxel):
    """Decompose s(ijk) - q(ijk) in the header's spatial unit."""
    translation = [srow[3] - qrow[3] for qrow, srow in
                   zip(q['matrix'][:3], s['matrix'][:3])]
    axes = [[index * (sv - qv) for qv, sv in zip(qcol, scol)]
            for index, qcol, scol in zip(voxel, q['basis'], s['basis'])]
    total = [math.fsum(components) for components in zip(translation, *axes)]
    return dict(origin=translation, axes=axes, total=total)


def inspect(path, voxel=None):
    fields = read_fields(path)
    shape = fields['dim'][1:fields['dim'][0]+1]
    if voxel is not None and (len(voxel)!=3 or any(not 0<=i<n for i,n in zip(voxel,shape))):
        raise HeaderError("所选体素越过有效范围，索引从零开始")
    unit_code = fields['xyzt_units'] & 7
    unit, mm_factor = UNITS.get(unit_code,('未知',None))
    q,s = (form(fields,k) for k in ('q','s'))
    indices = itertools.product(*[(0,n-1) for n in shape[:3]])
    corners = [measure(q,s,v,mm_factor) for v in indices]
    max_corner = None
    opposite = None
    if q['state']!='active' or s['state']!='active':
        relation = 'incomplete'
    else:
        relation = 'same_code' if q['code']==s['code'] else 'different_codes'
        opposite = q['handedness']!=s['handedness']
        if mm_factor is not None:
            max_corner = max(corners, key=lambda pt:pt['distance_mm'])
    selected = measure(q,s,voxel,mm_factor) if voxel is not None else None
    if relation != 'incomplete':
        for point in (max_corner, selected):
            if point is not None:
                point['displacement'] = displacement_terms(q, s, point['ijk'])
    return dict(source=Path(path).name, shape=shape, unit=unit, mm_per_unit=mm_factor,
                fields=fields, qform=q, sform=s, relation=relation,
                opposite_handedness=opposite, corners=corners, maximum=max_corner,
                selected=selected)


def vector(values):
    if values is None:
        return '—'
    return '('+', '.join(f'{v:.8g}' for v in values)+')'


def describe(report):
    fields=report['fields']
    lines=[f"双坐标体素尺  {report['source']}", f"维度 {vector(report['shape'])}   单位 {report['unit']}   端序 {fields['endian']}   gzip {fields['compressed']}"]
    for key in ('qform','sform'):
        item=report[key]
        lines.append(f"{key}   code {item['code']}  {item['space']}  {item['state']}")
        if item['state']=='active':
            lines.append("  " + ("右手" if item['handedness']=='right' else "左手") + "   基向量 i, j, k   " + "   ".join(map(vector,item['basis'])))
        elif 'reason' in item:
            lines.append("  "+item['reason'])
    notes={'incomplete':'双侧有效声明不足，仅列可计算坐标。',
           'same_code':'同类空间代码；仅凭 code 无法确认具体参考系相同。',
           'different_codes':'跨空间代码。距离仅为数值比较，不能用作配准误差。'}
    lines.append(notes[report['relation']])
    if report['mm_per_unit'] is None:
        lines.append('未知空间单位；坐标保留头中数值，不计算毫米距离。')
    if report['opposite_handedness']:
        lines.append('两套空间基的手性相反。')
    lines.append(f"角点中心 ijk | q [{report['unit']}] | s [{report['unit']}] | 数值差长 [mm]")
    def point(pt):
        distance=pt['distance_mm']
        return ' | '.join([vector(pt['ijk']),vector(pt['q']),vector(pt['s']),f'{distance:.8g}' if distance is not None else '—'])
    lines.extend(point(c) for c in report['corners'])
    if report['maximum'] is not None:
        lines.append('最大差的见证   '+point(report['maximum']))
    if report['selected'] is not None:
        lines.append('指定体素中心   '+point(report['selected']))
    for label, pt in (('最大差角点',report['maximum']), ('指定点',report['selected'])):
        if pt is None or 'displacement' not in pt:
            continue
        terms = pt['displacement']
        lines.append(f"{label} s−q 分解 [{report['unit']}]")
        for axis, contribution in zip(('原点','i 轴','j 轴','k 轴'),
                                      (terms['origin'], *terms['axes'])):
            lines.append(f'  {axis}  {vector(contribution)}')
        lines.append('  合计  '+vector(terms['total']))
    return '\n'.join(lines)


def json_safe(obj):
    if isinstance(obj, float) and not math.isfinite(obj):
        return str(obj)
    if isinstance(obj, list):
        return [json_safe(v) for v in obj]
    if isinstance(obj, dict):
        return {k:json_safe(v) for k,v in obj.items()}
    return obj


def main():
    p=argparse.ArgumentParser(description='只读核对 NIfTI-1 单文件中的 qform 和 sform 声明。')
    p.add_argument('image',type=Path,help='输入 .nii 或 .nii.gz')
    p.add_argument('--voxel',metavar=('I','J','K'),nargs=3,type=int,help='另查一个零起点体素中心')
    p.add_argument('--json',action='store_true',help='输出带原始字段、矩阵和角点的 JSON')
    args=p.parse_args()
    try:
        report=inspect(args.image,args.voxel)
    except (OSError,EOFError,zlib.error,HeaderError) as exc:
        print(f'无法核对：{exc}',file=sys.stderr)
        return 2
    print(json.dumps(json_safe(report),ensure_ascii=False,indent=2,allow_nan=False) if args.json else describe(report))
    return 0


if __name__=='__main__':
    sys.exit(main())
