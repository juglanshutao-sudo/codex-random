"""Record and replay successive, constrained edits of a Pixel Retrace source."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from retrace import Problem, coord, parse, require, run, solve


def digest(text):
    return sha256(text.encode('utf8')).hexdigest()


def target(p, text):
    require(isinstance(text,str), 'target must be X,Y=INK')
    point, sep, ink = text.partition('=')
    require(sep and ink in p.inks, 'target must be X,Y=INK with a known ink')
    return coord(p,point),ink


def load_source(path):
    require(path.stat().st_size <= 262144, 'source exceeds byte budget')
    with path.open(encoding='utf8',newline='') as stream:
        return stream.read()


def materialize(source, pins, choices):
    """Each accepted step must keep every pin and every earlier target."""
    require(isinstance(choices,list) and len(choices) <= 12, 'expected 0..12 steps')
    require(isinstance(pins,list) and len(pins)<=64 and all(isinstance(v,str) for v in pins),
            'expected up to 64 pins')
    original=parse(source)
    fixed={coord(original,v) for v in pins}
    steps=[]
    current=source
    for spec in choices:
        require(isinstance(spec,dict) and isinstance(spec.get('pick'),str), 'invalid step')
        p=parse(current)
        xy,ink=target(p,spec.get('want'))
        report=solve(p,[(xy,ink)],sorted(fixed))
        chosen=next((c for c in report['candidates'] if c['id']==spec['pick']),None)
        require(chosen, f"step {len(steps)+1}: unavailable candidate for {spec['want']}")
        current=chosen['source']
        steps.append(dict(want=spec['want'],pick=chosen['id'],sha256=digest(current),
                          after=chosen['after'],delta=chosen['delta'],source_lines=chosen['source_lines']))
        fixed.add(xy)
    return dict(format='pixel-path/1',source_sha256=digest(source),pins=pins,steps=steps),current


def replay(source,recipe):
    require(isinstance(recipe,dict) and recipe.get('format')=='pixel-path/1','unknown path format')
    require(recipe.get('source_sha256')==digest(source),'source fingerprint mismatch')
    actual,end=materialize(source,recipe.get('pins'),recipe.get('steps'))
    require(actual==recipe,'checkpoint mismatch')
    return end


def save_new(path,text):
    with path.open('x',encoding='utf8') as stream:
        stream.write(text)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest='mode',required=True)
    record=modes.add_parser('record',help='write a checkpointed JSON recipe')
    record.add_argument('source',type=Path)
    record.add_argument('--pin',action='append',default=[])
    record.add_argument('--step',nargs=2,action='append',required=True,metavar=('X,Y=INK','PICK'))
    record.add_argument('--out',required=True,type=Path)
    play=modes.add_parser('replay',help='verify all checkpoints and optionally emit new source')
    play.add_argument('source',type=Path);play.add_argument('recipe',type=Path)
    play.add_argument('--write',type=Path)
    args=parser.parse_args()
    try:
        source=load_source(args.source)
        if args.mode=='record':
            choices=[dict(want=w,pick=k) for w,k in args.step]
            recipe,end=materialize(source,args.pin,choices)
            save_new(args.out,json.dumps(recipe,indent=2)+'\n')
        else:
            require(args.recipe.stat().st_size<=4_000_000,'path file exceeds byte budget')
            recipe=json.loads(args.recipe.read_text(encoding='utf8'))
            end=replay(source,recipe)
            if args.write:
                save_new(args.write,end)
        print(f"{len(recipe['steps'])} checkpoints verified · {digest(end)}")
        print('\n'.join(run(parse(end))[0]))
    except (Problem,OSError,UnicodeError,ValueError) as exc:
        parser.exit(2,f'path: {exc}\n')


if __name__=='__main__':
    main()
