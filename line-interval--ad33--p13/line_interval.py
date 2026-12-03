#!/usr/bin/env python3
"""Query DWARF 5 address intervals without external libraries or executables."""
import argparse
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
from src.dwarfline import Index, decode, section_bytes


def addresses(words):
    for word in words:
        if not re.fullmatch(r'(?:0[xX])?[a-fA-F0-9]+', word):
            raise ValueError(f'invalid hexadecimal address: {word}')
        value = int(word, 16)
        if value >= 1 << 64:
            raise ValueError(f'address exceeds 64 bits: {word}')
        yield value


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    subs = ap.add_subparsers(dest='action', required=True)
    query = subs.add_parser('query', help='read hexadecimal addresses from argv or stdin')
    query.add_argument('elf', type=Path)
    query.add_argument('address', nargs='*')
    dump = subs.add_parser('rows', help='dump every line-program row in emission order')
    dump.add_argument('elf', type=Path)
    args = ap.parse_args()
    try:
        rows = decode(section_bytes(args.elf.read_bytes()))
        if args.action == 'rows':
            for row in rows:
                print(json.dumps(row.export()))
        else:
            index = Index(rows)
            words = args.address or (w for line in sys.stdin for w in line.split())
            for address in addresses(words):
                hits = index.find(address)
                status = ('unmapped', 'mapped', 'ambiguous')[min(len(hits), 2)]
                print(json.dumps(dict(address=hex(address), status=status, matches=hits)))
    except (OSError, ValueError) as err:
        print(f'line-interval: {err}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
