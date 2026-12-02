"""Recover and verify full straight-seam assembly plans for a convex patchwork."""
import argparse
import json
import sys
from pathlib import Path
from geometry import block
from planner import minimum_depth, solve
from replay import verify
from sheet import pages, packet, write_pdf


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
    plan.add_argument('--sheet',type=Path,help='write a numbered .svg, printable .html packet or A4 .pdf')
    plan.add_argument('--order',choices=('first','min-depth'),default='first',
                      help='first valid plan, or minimize dependent join rounds')
    check.add_argument('witness',type=Path)
    args = cli.parse_args(argv)
    try:
        outline,pieces = block(read(args.block))
        if args.command=='replay':
            print(verify(outline,pieces,read(args.witness)))
        else:
            cert = (minimum_depth if args.order=='min-depth' else solve)(outline,pieces)
            verify(outline,pieces,cert)
            if args.sheet:
                diagrams = pages(outline,pieces,cert)
                outputs = {args.sheet:diagrams[0]}
                suffix = args.sheet.suffix.lower()
                if suffix not in ('.html','.svg','.pdf'):
                    raise ValueError('sheet filename must end with .svg, .html or .pdf')
                if suffix=='.html':
                    outputs[args.sheet] = packet(diagrams)
                companion = args.sheet.with_name(args.sheet.name+'.print.html')
                if suffix=='.svg' and (len(diagrams)>1 or companion.exists()):
                    outputs[companion] = packet(diagrams)
                for path in outputs:
                    if path.resolve()==args.block.resolve() or (path.exists() and path.samefile(args.block)):
                        raise ValueError('sheet and block paths must differ')
                for path,content in outputs.items():
                    if suffix=='.pdf':
                        write_pdf(path,diagrams)
                    else:
                        path.write_text(content+'\n',encoding='utf-8')
                if len(diagrams)>1 and suffix=='.svg':
                    print(f'{len(diagrams)} A4 sheets: print {companion}',file=sys.stderr)
            print(json.dumps(cert,indent=2))
        return 0
    except (ValueError,OSError,RecursionError) as exc:
        print('error:',exc,file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
