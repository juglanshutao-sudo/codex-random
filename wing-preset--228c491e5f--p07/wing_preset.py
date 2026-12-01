#!/usr/bin/env python3
"""Offline prop crew paperwork. Uses only the Python standard library."""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from ledger import PlanError, load_plan, replay
from paperwork import select_notice, compare, render_diff, render_packet, sheets


def emit(content, out, sources):
    if not out:
        print(content)
        return
    dest = Path(out)
    if any(dest.resolve() == Path(source).resolve() for source in sources):
        raise PlanError("choose an output path different from the source prompt book")
    with NamedTemporaryFile('w', dir=dest.parent, prefix='.wing-', encoding='utf-8', delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(content+'\n')
            stream.close()
            os.replace(tmp,dest)
        finally:
            tmp.unlink(missing_ok=True)


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command',required=True)
    audit = commands.add_parser('audit',help='check custody and print a rehearsal summary')
    audit.add_argument('plan')
    packet = commands.add_parser('packet',help='build a printable packet or machine-readable sheets')
    packet.add_argument('plan')
    packet.add_argument('--sheet',action='append',help='include a page key, e.g. wing/left (repeatable)')
    diff = commands.add_parser('diff',help='compare two rehearsals and list affected paper instructions')
    diff.add_argument('before')
    diff.add_argument('after')
    diff.add_argument("--sheet", action="append", help="include a changed role sheet (repeatable)")
    for child in (packet,diff):
        child.add_argument('--format',choices=('html','json'),default='html')
        child.add_argument('-o','--out',help='write atomically to a file; default stdout')
    ns = parser.parse_args(args)
    try:
        if ns.command == 'diff':
            old, new = load_plan(ns.before), load_plan(ns.after)
            result = compare(old,new)
            if ns.sheet:
                result = select_notice(result, ns.sheet)
            content = render_diff(old,new,result) if ns.format == 'html' else json.dumps(result,ensure_ascii=False,indent=2)
            emit(content,ns.out,[ns.before,ns.after])
            return 0
        plan = load_plan(ns.plan)
        run = replay(plan)
        if ns.command == 'audit':
            print(f"{plan['title']} · {plan['revision']} | {len(plan['props'])} copies | {len(run['trace'])} moves")
            for key, entry in run['trace'].items():
                if entry['status'] != 'ok':
                    m, before = entry['move'], entry['before']
                    print(f"{entry['status']} {m['cue']}/{m['step']} {m['prop']} · {key}: expected {m['from']}, "
                          f"replay position {before['position']}, last confirmed {before['last'] or 'preset'}")
            held = sorted(k for k,s in run['final'].items() if s['conflict'])
            print('Hold for physical check: '+', '.join(held) if held else 'All planned handoffs reconcile.')
            return 2 if held else 0
        pages = sheets(plan,run)
        if ns.sheet:
            for key in ns.sheet:
                if key not in pages:
                    raise PlanError(f"unknown sheet {key!r}; available: {', '.join(pages)}")
            pages = {key: pages[key] for key in ns.sheet}
        data = dict(production=plan['production'],revision=plan['revision'],pages=pages)
        content = render_packet(plan,pages) if ns.format == 'html' else json.dumps(data,ensure_ascii=False,indent=2)
        emit(content,ns.out,[ns.plan])
        return 0
    except (OSError,ValueError,UnicodeError) as exc:
        print(f"wing-preset: {exc}",file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
