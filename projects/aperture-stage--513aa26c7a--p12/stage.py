"""Render a scene directory or edit one grid rectangle, viewpoint, or layer gap."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode=True
from scene import read, validate, analyse, edit_rect
from fold_drawing import drawing
from folding import span_checks, description, fold_study
from plates import plate, strip, preview, assembly, sideview


def json_text(value):
    return json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n'


def render(s,dest):
    if dest.exists():
        raise ValueError(f'output already exists: {dest}')
    report,tiles=analyse(s)
    checks=span_checks(s)
    report["fold_spans"]=checks
    study=fold_study(s)
    report["fold_study"]=study
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        folder=Path(scratch)/'stage'
        folder.mkdir()
        files={'scene.json':json_text(s),'front.svg':preview(s,tiles),'side.svg':sideview(s),
               'assembly.svg':assembly(s),'fold-study.svg':drawing(s,study),'bellows-left.svg':strip(s,'LEFT'),
               'bellows-right.svg':strip(s,'RIGHT'),'report.json':json_text(report)}
        names=['Layer | Depth (mm) | Visible material (%) | First-hit area on front (mm2) | Loose parts',
               '--- | ---: | ---: | ---: | ---:']
        for i,l in enumerate(report['layers']):
            files[f'plate-{i+1:02d}.svg']=plate(s,i)
            names.append(f'{i+1} {l["name"]} | {l["depth_mm"]:.2f} | {l["material_visible_pct"]:.2f} | {l["visible_front_mm2"]:.3f} | {len(l["loose_components"])}')
        files['summary.md']='\n'.join(names)+f'\n\nFront opening {report["front_open_mm2"]:.3f} mm². Escaped rays cover {report["escaped_front_mm2"]:.3f} mm².\n'
        files['summary.md']+='\n## Ideal inward fold clearance\n\n'+'\n'.join('- '+description(span) for span in checks)+'\n'
        for name,body in files.items():
            (folder/name).write_text(body,encoding='utf8')
        os.rename(folder,dest)
    for span in checks:
        if span['status']!='clear':
            print(description(span))
    print(f'{dest}: {len(report["layers"])} layers, {len(files)} files')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(required=True,dest='action')
    render_args=sub.add_parser('render',help='export into a new directory')
    edit=sub.add_parser('edit',help='save a new scene with one geometric edit')
    for p in (edit,render_args):
        p.add_argument('scene',type=Path)
        p.add_argument('output',type=Path)
    ops=edit.add_mutually_exclusive_group(required=True)
    ops.add_argument('--eye',type=float,nargs=3,metavar=('X','Y','DISTANCE'))
    ops.add_argument('--gap',type=float,nargs=2,metavar=('LAYER','GAP_MM'))
    ops.add_argument('--rect',nargs=6,metavar=('LAYER','X','Y','WIDTH','HEIGHT','keep|hole'))
    ops.add_argument('--opening',type=float,metavar='FRACTION',help='fold-study depth fraction from 0 to 1')
    args=parser.parse_args()
    try:
        s=read(args.scene)
        if args.action=='render':
            render(s,args.output)
            return
        if args.opening is not None:
            s['opening_fraction']=args.opening
        elif args.eye:
            s['eye']=dict(zip(('x_mm','y_mm','distance_mm'),args.eye))
        elif args.gap:
            layer,gap=args.gap
            if not layer.is_integer() or not 2<=layer<=len(s['layers']):
                raise ValueError('gap layer must be an integer from 2 to the last layer')
            s['layers'][int(layer)-1]['gap_before_mm']=gap
        else:
            layer,*coords,mode=args.rect
            if mode not in ('keep','hole'):
                raise ValueError('rectangle mode must be keep or hole')
            edit_rect(s,int(layer),map(float,coords),'#' if mode=='keep' else '.')
        validate(s)
        with args.output.open('x',encoding='utf8') as out:
            out.write(json_text(s))
        print(f'Saved {args.output}')
    except (ValueError,OSError) as exc:
        parser.exit(2,f'Error: {exc}\n')

if __name__=='__main__':
    main()
