"""Make plates, verify an edition, or render a particular signed fan setting."""
import argparse
from pathlib import Path

from edition import project, read_edition, verify, write_edition
from proof import broadside
from foldguide import make_guide


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    build=sub.add_parser('build',help='Print and prove a new folio')
    build.add_argument('--leaves',type=int,default=36)
    build.add_argument('--band',type=float,default=1.,help='Maximum exposed strip (mm)')
    build.add_argument('--thickness',type=float,default=.8,help='Designed finished leaf thickness (mm)')
    build.add_argument('--output',type=Path,required=True)
    for cmd in ('verify','view'):
        p=sub.add_parser(cmd)
        p.add_argument('--edition',type=Path,default=Path(__file__).resolve().parent/'edition')
        if cmd=='view':
            p.add_argument('--fan',type=float,required=True,help='Signed slip fraction: -1..1')
            p.add_argument('--angle',type=float,help='Signed camera tilt in degrees, default 90 * fan')
            p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    try:
        if args.cmd=='build':
            write_edition(args.output,args.leaves,args.band,args.thickness)
            verify(args.output)
            spec,strips=read_edition(args.output)
            make_guide(args.output,spec)
            broadside(args.output,spec,strips)
            print(f"{spec['leaves']} leaves ready in {args.output}")
        elif args.cmd=='verify':
            for name,value in verify(args.edition).items():
                print(name,value)
        else:
            spec,strips=read_edition(args.edition)
            result=project(spec,strips,args.fan,args.angle)
            result.save(args.output)
            print(f'{result.width} x {result.height} px')
    except (ValueError,OSError,KeyError) as exc:
        parser.exit(2,f'{parser.prog}: {exc}\n')


if __name__=='__main__':
    main()
