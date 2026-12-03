#!/usr/bin/env python3
"""Migrate a UTF-8 GIFT choice bank and audit its delivered scores."""
import argparse
import os
from contextlib import contextmanager
from decimal import InvalidOperation
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from audit import audit
from gift import read_bank
from package import write_bank


@contextmanager
def destination(target, inputs):
    if any(target.resolve() == source.resolve() or
           (target.exists() and source.exists() and target.samefile(source)) for source in inputs):
        raise ValueError('output must differ from the input files')
    with NamedTemporaryFile(dir=target.parent, prefix='.press-', delete=False) as handle:
        path = Path(handle.name)
    try:
        yield path
        os.replace(path, target)
    finally:
        path.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    convert = commands.add_parser('convert', help='write an item-bank ZIP after parsing all source questions')
    review = commands.add_parser('review', help='reopen the ZIP and compare every legal response against the source')
    for command in (convert, review):
        command.add_argument('source', type=Path)
    review.add_argument('package', type=Path)
    review.add_argument('--responses', action='store_true', help='write one row per response instead of one per option')
    for command in (convert, review):
        command.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        questions = read_bank(args.source.read_text(encoding='utf-8-sig'))
        if args.command == 'convert':
            with destination(args.output, [args.source]) as path:
                write_bank(path, questions)
            print(f'Packaged {len(questions)} items → {args.output}')
        else:
            with destination(args.output, [args.source, args.package]) as path:
                with path.open('w', encoding='utf-8', newline='') as f:
                    count = audit(questions, args.package, f, responses=args.responses)
            print(f'Verified {len(questions)} items and {count} responses → {args.output}')
        return 0
    except (OSError, InvalidOperation, ValueError, KeyError, IndexError, ParseError, BadZipFile) as exc:
        print(f'{args.source}: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
