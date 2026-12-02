"""Compare two Sieve scripts against a directory of exported email messages."""
import argparse
import json
import sys
from pathlib import Path

from mailroute import read_headers, run
from sieve_rules import InputError, Parser


def compile_file(path):
    try:
        text = path.read_text(encoding='utf-8')
    except UnicodeDecodeError as exc:
        raise InputError(f'{path}: script must be UTF-8') from exc
    return Parser(text, path).parse()


def compare(old, new, directory):
    scripts = [compile_file(path) for path in (old, new)]
    if not directory.is_dir():
        raise InputError(f'{directory}: expected a directory of .eml files')
    files = sorted(path for path in directory.iterdir() if path.is_file() and path.suffix.lower() == '.eml')
    if not files:
        raise InputError(f'{directory}: no .eml files')
    rows = []
    for path in files:
        with path.open('rb') as stream:
            fields = read_headers(stream, path)
        before, after = (run(script, fields) for script in scripts)
        rows.append({'file': path.name, 'changed': before['folders'] != after['folders'],
                     'old': before, 'new': after})
    return {'old_script': old.name, 'new_script': new.name, 'total': len(rows),
            'changed': [row['file'] for row in rows if row['changed']], 'messages': rows}


def display(result):
    def trace(run_result):
        branches = ', '.join(f"{b['branch']}@{b['line']} {'hit' if b['taken'] else 'miss'}"
                             for b in run_result['branches']) or 'no condition'
        actions = ', '.join(f"{a['kind']}@{a['line'] or 'end'} {a['folder']!r}"
                            for a in run_result['actions'])
        stop = f" | stop@{run_result['stop_line']}" if run_result['stop_line'] else ''
        return f'{branches} | {actions}{stop}'

    print(f"{result['old_script']} → {result['new_script']}   {len(result['changed'])}/{result['total']} changed")
    for row in result['messages']:
        print(f"\n{'CHANGED' if row['changed'] else 'same':7} {row['file']!r}")
        for side in ('old', 'new'):
            print(f"  {side}  {trace(row[side])}")
    print('\nChanged files:', ', '.join(repr(x) for x in result['changed']) or '(none)')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old', type=Path, help='baseline UTF-8 .sieve')
    parser.add_argument('new', type=Path, help='candidate UTF-8 .sieve')
    parser.add_argument('mail', type=Path, help='directory of .eml files')
    parser.add_argument('--json', action='store_true', help='emit a machine-readable report')
    args = parser.parse_args()
    try:
        result = compare(args.old, args.new, args.mail)
    except (InputError, OSError) as exc:
        parser.exit(2, f'{exc}\n')
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        display(result)


if __name__ == '__main__':
    main()
