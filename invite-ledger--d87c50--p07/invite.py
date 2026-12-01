#!/usr/bin/env python3
"""Create an auditable offline report from individual iTIP message files."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

# Keep single-file command runs read-only in an installed project directory.
sys.dont_write_bytecode = True
from itip import parse_message
from ledger import InputError, reconcile


def display(value):
    return json.dumps(value, ensure_ascii=False)


def text_report(events):
    lines = []
    for row in events:
        rid = row['recurrence_id']
        label = f"{rid['type']} {rid['value']}" if rid else 'master'
        lines.append(f"{row['decision'].upper()}  {display(row['uid'])}  {label}")
        title = '  ' + display(row['summary']) if row['summary'] is not None else ''
        lines.append(f"  revision {row['sequence']} at {row['dtstamp']}{title}")
        if row['record_decision'] != row['decision']:
            lines.append(f"  Series decision supersedes occurrence record ({row['record_decision']}).")
        for i, rank in enumerate(row['history']):
            variants = rank['variants']
            state = 'head' if not i else 'older'
            if len(variants) > 1:
                state += ', conflicting'
            lines.append(f"  {state} {rank['sequence']}/{rank['dtstamp']}")
            for v in variants:
                sources = ', '.join(f"{display(s['file'])} VEVENT[{s['vevent']}]"
                                    for s in v['components'])
                lines.append(f"    {v['method']}  {sources}")
                if len(variants) > 1:
                    lines.extend('      ' + display(p) for p in v['properties'])
        lines.append('')
    return '\n'.join(lines)


def write_report(path, content):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                         dir=path.parent, prefix='.invite-', delete=False) as f:
            temporary = Path(f.name)
            f.write(content)
        os.replace(temporary, path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    cmd = argparse.ArgumentParser(description=__doc__,
        epilog='Exit statuses: 0 resolved, 2 invalid input or I/O, 3 unresolved head conflict.')
    cmd.add_argument('files', type=Path, nargs='+', help='one scheduling VCALENDAR per file, with one or more same-UID VEVENTs')
    cmd.add_argument('--format', choices=('text', 'json'), default='text')
    cmd.add_argument('--output', type=Path, help='write a complete report atomically (default: stdout)')
    args = cmd.parse_args(argv)
    try:
        records = []
        for path in sorted(set(args.files)):
            if args.output and args.output.resolve() == path.resolve():
                raise InputError(f'output would replace input file {path}')
            try:
                records.extend(parse_message(path.read_bytes(), str(path)))
            except InputError as exc:
                raise InputError(f'{path}: {exc}') from exc
        events = reconcile(records)
        conflicts = sum(r['record_decision'] == 'conflict' for r in events)
        report = {'format': 'invite-ledger/1', 'head_conflicts': conflicts, 'events': events}
        content = (json.dumps(report, ensure_ascii=False, indent=2) + '\n'
                   if args.format == 'json' else text_report(events))
        if args.output:
            write_report(args.output, content)
        else:
            sys.stdout.write(content)
        return 3 if conflicts else 0
    except (InputError, OSError) as exc:
        print(f'invite: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
