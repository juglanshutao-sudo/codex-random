#!/usr/bin/env python3
"""Proof Loom command line."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from checker import sequent_text, verify

MAX_BYTES = 8 * 1024 * 1024


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON field {key!r}')
        result[key] = value
    return result


def load(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('certificate exceeds 8 MiB')
    return json.loads(data.decode('utf-8'), object_pairs_hook=unique_object)


def save(cert, path):
    payload = (json.dumps(cert, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8')
    if len(payload) > MAX_BYTES:
        raise ValueError('certificate exceeds 8 MiB export limit')
    # Publish the complete document in one replace, including when an older
    # certificate exists at the same destination.
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        pending = Path(temp.name)
        try:
            temp.write(payload)
            temp.close()
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)


def main():
    cli = argparse.ArgumentParser(description="Proof Loom · classical propositional logic")
    commands = cli.add_subparsers(dest='command', required=True)
    solve = commands.add_parser('solve', help='prove a formula or find a countermodel')
    solve.add_argument('formula', help="e.g. '(p -> q) -> (!q -> !p)'")
    solve.add_argument('-o', '--out', type=Path, help='write a reusable JSON certificate')
    check = commands.add_parser('check', help='replay an existing certificate independently')
    check.add_argument('file', type=Path)
    check.add_argument('--formula', help='also bind certificate to this expected goal')
    explain = commands.add_parser('explain', help='inspect a verified proof step or evaluate a countermodel')
    explain.add_argument('file', type=Path)
    explain.add_argument('--at', metavar='ADDRESS', help='proof step or subformula address, e.g. 1.1')
    explain.add_argument('--formula', help='also bind the explanation to this expected goal')
    for command in (solve, check):
        command.add_argument('--tree', action='store_true', help='display reconstructed sequents')
    args = cli.parse_args()

    def trace(path, context, rule, name):
        print(f'{path:12} {rule:5} {sequent_text(context)}    [{name}]')

    try:
        if args.command == 'solve':
            from prover import solve as generate
            cert = generate(args.formula)
        else:
            cert = load(args.file)
        if args.command == 'explain':
            from explain import inspect
            print(inspect(cert, args.at, args.formula))
            return 0
        verdict = verify(cert, args.formula, trace if args.tree else None)
        print(verdict)
        if cert['kind'] == 'countermodel':
            for name, value in sorted(cert['assignment'].items()):
                print(f'  {name} = {str(value).lower()}')
        if args.command == 'solve' and args.out:
            save(cert, args.out)
            print(f'Certificate saved to {args.out}')
        return 0
    except (ValueError, OSError, RecursionError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
