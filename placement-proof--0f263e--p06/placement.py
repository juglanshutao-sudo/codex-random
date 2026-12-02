#!/usr/bin/env python3
"""Audit a named pair of placement lists using per-side fiducials."""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

SIDES = ('top', 'bottom')
UNITS = {'mm': 1.0, 'in': 25.4}
COLUMNS = ('ref', 'status', 'cad_side', 'cpl_side', 'package', 'cad_line', 'cpl_line',
           'cad_x_mm', 'cad_y_mm', 'expected_x_mm', 'expected_y_mm', 'actual_x_mm',
           'actual_y_mm', 'dx_mm', 'dy_mm', 'distance_mm', 'cad_raw_deg', 'cpl_raw_deg',
           'expected_ccw_deg', 'actual_ccw_deg', 'delta_deg', 'offset_deg', 'angle_evidence')

class InputError(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise InputError(message)

def number(value, label):
    require(isinstance(value, (int, float, str)) and not isinstance(value, bool), f'{label}: expected number')
    try:
        n = float(value)
    except ValueError as e:
        raise InputError(f'{label}: invalid number {value!r}') from e
    require(math.isfinite(n), f'{label}: nonfinite number')
    return n

@dataclass(frozen=True)
class Part:
    ref: str
    package: str
    side: str
    point: complex
    angle: float
    line: int

def coordinate(raw, unit, label):
    m = re.fullmatch(r'\s*([+\-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+\-]?\d+)?)\s*(mm|in)?\s*', raw, re.I)
    require(m is not None, f'{label}: invalid coordinate {raw!r}')
    require(not m[2] or m[2].lower() == unit, f'{label}: coordinate conflicts with {unit} profile')
    return number(float(m[1]) * UNITS[unit], label)

def csv_records(stream, kind):
    names = (['Ref', 'Package', 'Side', 'PosX', 'PosY', 'Rot'] if kind == 'cad' else
             ['Designator', None, 'Layer', 'Mid X', 'Mid Y', 'Rotation'])
    reader = csv.reader(stream, strict=True)
    header = [s.strip().lower() for s in next(reader, [])]
    require(len(header) == len(set(header)), 'duplicate CSV column')
    require(all(s is None or s.lower() in header for s in names), f'missing columns; expected {names}')
    for row in reader:
        if not row or all(not s.strip() for s in row):
            continue
        require(len(row) == len(header), f'line {reader.line_num}: CSV width mismatch')
        yield reader.line_num, [row[header.index(s.lower())].strip() if s else '' for s in names]

def pos_records(stream, unit):
    seen_unit = False
    for line, raw in enumerate(stream, 1):
        s = raw.strip()
        if s.startswith('## Unit'):
            m = re.match(r'## Unit\s*=\s*(mm|inches|in|inch)\s*,\s*Angle\s*=\s*deg\.?\s*$', s, re.I)
            require(m and ('mm' if m[1].lower() == 'mm' else 'in') == unit, f'line {line}: POS units/profile mismatch')
            seen_unit = True
        if not s or s.startswith('#'):
            continue
        require(seen_unit, f'line {line}: missing POS unit declaration')
        fields = s.split()
        require(len(fields) >= 7, f'line {line}: invalid POS row')
        yield line, [fields[0], fields[-5], fields[-1], fields[-4], fields[-3], fields[-2]]

def read_parts(path, kind, unit):
    require(unit in UNITS, f'{kind}_unit must be mm or in')
    parts = {}
    with path.open(encoding='utf-8-sig', newline='') as stream:
        parser = pos_records(stream, unit) if kind == 'cad' and path.suffix.lower() == '.pos' else csv_records(stream, kind)
        for line, (ref, package, layer, x, y, a) in parser:
            tag = f'{path.name}:{line}'
            require(ref and ref not in parts, f'{tag}: empty or duplicate ref {ref!r}')
            side = {'f.cu':'top','b.cu':'bottom','top':'top','bottom':'bottom'}.get(layer.lower())
            require(side, f'{tag}: unknown side {layer!r}')
            p = complex(coordinate(x, unit, tag), coordinate(y, unit, tag))
            parts[ref] = Part(ref, package, side, p, number(a, tag), line)
    require(parts, f'{path.name}: no parts')
    return parts

def pair(p):
    return [p.real, p.imag]

def apply_model(m, p, point=True):
    a, b, c, d = m['matrix']
    result = complex(a*p.real+b*p.imag, c*p.real+d*p.imag)
    return result + complex(*m['translation_mm']) if point else result

def fit_side(side, refs, cad, cpl, tolerance):
    require(isinstance(refs, list) and len(refs) >= 3 and all(isinstance(r,str) for r in refs)
            and len(refs) == len(set(refs)), f'{side}: need at least three distinct reference names')
    for ref in refs:
        require(ref in cad and ref in cpl and cad[ref].side == side == cpl[ref].side,
                f'{side}: missing or wrong-side fiducial {ref}')
    a, b = (cad[r].point for r in refs[:2])
    u, v = (cpl[r].point for r in refs[:2])
    require(abs(b-a) > 1e-10 and abs(v-u) > 1e-10, f'{side}: coincident fitting points')
    candidates = []
    for name, sign in [('proper', 1), ('mirrored', -1)]:
        delta = b-a if sign == 1 else (b-a).conjugate()
        rotation = ((v-u) / abs(v-u)) * (delta / abs(delta)).conjugate()
        model = dict(kind=name, matrix=[rotation.real,-sign*rotation.imag,rotation.imag,sign*rotation.real],
                     translation_mm=[0,0])
        model['translation_mm'] = pair((u+v)/2 - apply_model(model,(a+b)/2))
        model['residuals_mm'] = {r: abs(apply_model(model,cad[r].point)-cpl[r].point) for r in refs}
        model['accepted'] = max(model['residuals_mm'].values()) <= tolerance + 1e-10
        candidates.append(model)
    accepted = [m for m in candidates if m['accepted']]
    status = 'verified' if len(accepted)==1 else ('ambiguous' if accepted else 'inconsistent')
    return dict(status=status, fit=refs[:2], holdout=refs[2:], candidates=candidates,
                selected=accepted[0]['kind'] if len(accepted)==1 else None)

def convention(raw, entry):
    if entry is None:
        return None
    require(isinstance(entry,dict) and entry.get('sense') in ('cw','ccw'), 'angle convention needs sense=cw|ccw')
    sign = 1 if entry['sense'] == 'ccw' else -1
    return (number(entry['zero_ccw_deg'],'zero_ccw_deg') + sign*raw) % 360

def audit(cad, cpl, cfg):
    limits = {k:number(cfg[k],k) for k in ('fiducial_mm','position_mm','angle_deg')}
    require(all(v>=0 for v in limits.values()) and limits['angle_deg'] <= 180, 'tolerances must be nonnegative; angle at most 180')
    sides = {p.side for p in cad.values()}
    require(isinstance(cfg['fiducials'],dict) and set(cfg['fiducials']) == sides, 'configure fiducials for every CAD side')
    frames = {s:fit_side(s, refs, cad, cpl, limits['fiducial_mm']) for s,refs in cfg['fiducials'].items()}
    angles = cfg.get('angles',{})
    offsets = cfg.get('package_offsets',{})
    require(isinstance(angles,dict) and isinstance(offsets,dict), 'angles and package_offsets must be objects')
    records = []
    for ref in sorted(set(cad) | set(cpl)):
        p, q = cad.get(ref), cpl.get(ref)
        row = {'ref':ref}
        if p:
            row.update(cad_side=p.side,package=p.package,cad_line=p.line,cad_raw_deg=p.angle,
                       cad_x_mm=p.point.real,cad_y_mm=p.point.imag)
        if q:
            row.update(cpl_side=q.side,cpl_line=q.line,cpl_raw_deg=q.angle,actual_x_mm=q.point.real,actual_y_mm=q.point.imag)
        issues = []
        if not p or not q:
            issues.append('missing_cad' if not p else 'missing_cpl')
        elif p.side != q.side:
            issues.append('wrong_side')
        else:
            f = frames[p.side]
            if f['selected'] is None:
                issues.append(f['status']+'_frame')
            else:
                m = next(x for x in f['candidates'] if x['kind']==f['selected'])
                expected = apply_model(m,p.point)
                err = q.point - expected
                row.update(expected_x_mm=expected.real,expected_y_mm=expected.imag,dx_mm=err.real,
                           dy_mm=err.imag,distance_mm=abs(err))
                if abs(err) > limits['position_mm'] + 1e-10:
                    issues.append('position')
                if ref in cfg['fiducials'][p.side]:
                    row['angle_evidence'] = 'fiducial; orientation excluded'
                else:
                    arc = angles.get(p.side,{})
                    require(isinstance(arc,dict),'angles side entry must be an object')
                    source, target = convention(p.angle,arc.get('cad')), convention(q.angle,arc.get('cpl'))
                    offset = offsets.get(p.package)
                    if offset is not None:
                        require(isinstance(offset,dict) and isinstance(offset.get('evidence'),str) and offset['evidence'].strip(),
                                f'{p.package}: record offset evidence')
                        row.update(offset_deg=number(offset['deg'],'offset'), angle_evidence=offset['evidence'])
                    if target is not None:
                        row['actual_ccw_deg'] = target
                    if source is None or target is None or offset is None:
                        issues.append('angle_unknown')
                    else:
                        rad = math.radians(source)
                        ray = apply_model(m, complex(math.cos(rad),math.sin(rad)), point=False)
                        angle = (math.degrees(math.atan2(ray.imag,ray.real)) + row['offset_deg']) % 360
                        difference = (target-angle+180) % 360-180
                        row.update(expected_ccw_deg=angle,delta_deg=difference)
                        if abs(difference) > limits['angle_deg'] + 1e-10:
                            issues.append('rotation')
        row['status'] = '|'.join(issues) or 'ok'
        records.append(row)
    return frames, records

def overlay(path, records, frames):
    ns='http://www.w3.org/2000/svg'
    ET.register_namespace('', ns)
    def add(parent, tag, **attrs):
        return ET.SubElement(parent, '{%s}%s' % (ns,tag), {k.replace('_','-'):str(v) for k,v in attrs.items()})
    root=ET.Element('{%s}svg'%ns,viewBox='0 0 1000 485')
    add(root,'rect',width=1000,height=485,fill='#fcfaf5')
    add(root,'text',x=22,y=30,font_size=21).text='Placement proof   /   factory coordinate frame'
    add(root,'text',x=22,y=55,font_size=14).text='CAD prediction: blue ring   ·   CPL: dark cross   ·   exceptions: red   ·   individual marks have hover details'
    for col,side in enumerate(SIDES):
        x0=col*500+22
        f=frames.get(side,{})
        add(root,'text',x=x0,y=90,font_size=18).text=f"{side.upper()}   /   {f.get('selected') or f.get('status','no CAD side')}"
        marks=[]
        for r in records:
            if r.get('cad_side')==side and 'expected_x_mm' in r:
                marks.append((r,'expected'))
            if r.get('cpl_side')==side:
                marks.append((r,'actual'))
        if not marks:
            continue
        xs=[r[t+'_x_mm'] for r,t in marks]
        ys=[r[t+'_y_mm'] for r,t in marks]
        scale=min(438/max(max(xs)-min(xs),1),320/max(max(ys)-min(ys),1))
        for (r,t),x,y in zip(marks,xs,ys):
            xx=x0+10+(x-min(xs))*scale
            yy=437-(y-min(ys))*scale
            g=add(root,'g')
            add(g,'title').text=f"{r['ref']} · {t} ({x:.4f}, {y:.4f}) mm · {r['status']}"
            color=('#14649a' if t=='expected' else '#272d31') if r['status']=='ok' else '#ac3828'
            if t=='expected':
                add(g,'circle',cx=xx,cy=yy,r=4.3,fill='none',stroke=color,stroke_width=1.5)
            else:
                add(g,'path',d=f'M {xx-3} {yy} h 6 M {xx} {yy-3} v 6',stroke=color)
                if r['status']!='ok':
                    add(g,'text',x=xx+5,y=yy-3,font_size=10,fill=color).text=r['ref']
        add(root,'text',x=x0,y=469,font_size=12).text=f'X {min(xs):.3f} … {max(xs):.3f} mm    Y {min(ys):.3f} … {max(ys):.3f} mm    +Y up'
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)

def run(args):
    paths=[Path(v) for v in (args.cad,args.cpl,args.profile)]
    cfg=json.loads(paths[2].read_text(encoding='utf-8'))
    require(isinstance(cfg,dict), 'expected JSON profile object')
    cad=read_parts(paths[0],'cad',cfg['cad_unit'])
    cpl=read_parts(paths[1],'cpl',cfg['cpl_unit'])
    frames,rows=audit(cad,cpl,cfg)
    counts=dict(sorted(Counter(r['status'] for r in rows).items()))
    summary={'result':'review' if any(r['status']!='ok' for r in rows) else 'clear',
             'counts':counts,'cad_rows':len(cad),'cpl_rows':len(cpl),'frames':frames,'profile':cfg,
             'inputs':{role:{'filename':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
                       for role,p in zip(('cad','cpl','profile'),paths)}}
    dest=Path(args.out)
    require(not dest.exists(), f'output {dest} exists; choose a new directory')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.placement-',dir=dest.parent) as temp:
        stage=Path(temp)/'report'
        stage.mkdir()
        with (stage/'parts.csv').open('w',encoding='utf-8',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        (stage/'report.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
        overlay(stage/'overlay.svg',rows,frames)
        os.rename(stage,dest)
    print(summary['result'],json.dumps(counts),'→',dest)
    return int(summary['result']=='review')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg,desc in [('cad','KiCad CSV or ASCII .pos'),('cpl','factory CSV'),('profile','job conventions JSON')]:
        parser.add_argument(arg,help=desc)
    parser.add_argument('--out',required=True,help='new report directory')
    try:
        return run(parser.parse_args())
    except (ValueError,KeyError,TypeError,OSError,csv.Error,OverflowError) as e:
        print(f'input error: {e}',file=sys.stderr)
        return 2

if __name__=='__main__':
    sys.exit(main())
