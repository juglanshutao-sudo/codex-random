"""Recover and verify full straight-seam assembly plans for a convex patchwork."""
import argparse
import json
import sys
from pathlib import Path
from geometry import block
from planner import solve
from replay import verify
from sheet import sheet


def strict_object(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError(f'duplicate key {k!r}')
        result[k]=v
    return result


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=strict_object)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='command',required=True)
    plan = sub.add_parser('plan',help='emit a verified JSON plan or obstruction to stdout')
    check = sub.add_parser('replay',help='check an existing witness against its block')
    for cmd in (plan,check):
        cmd.add_argument('block',type=Path)
    plan.add_argument('--sheet',type=Path,help='write a numbered SVG assembly index')
    check.add_argument('witness',type=Path)
    args = cli.parse_args(argv)
    try:
        outline,pieces = block(read(args.block))
        if args.command=='replay':
            print(verify(outline,pieces,read(args.witness)))
        else:
            cert = solve(outline,pieces)
            verify(outline,pieces,cert)
            if args.sheet:
                if args.sheet.resolve()==args.block.resolve() or (args.sheet.exists() and args.sheet.samefile(args.block)):
                    raise ValueError('sheet and block paths must differ')
                args.sheet.write_text(sheet(outline,pieces,cert)+'\n',encoding='utf-8')
            print(json.dumps(cert,indent=2))
        return 0
    except (ValueError,OSError,RecursionError) as exc:
        print('error:',exc,file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
