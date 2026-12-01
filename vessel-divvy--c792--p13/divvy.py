#!/usr/bin/env python3
"""Vessel Divvy CLI."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from model import Instance, read_json
from verify import InvalidCertificate, verify


def write_output(path, source, content):
    if path == '-':
        sys.stdout.write(content)
        return
    dest = Path(path)
    if source != '-' and (dest.resolve() == Path(source).resolve() or
                          dest.exists() and dest.samefile(source)):
        raise ValueError("output would overwrite the input")
    with tempfile.NamedTemporaryFile('w', dir=dest.parent, encoding='utf-8', delete=False) as tmp:
        name = tmp.name
        try:
            tmp.write(content)
            tmp.close()
            os.replace(name,dest)
        finally:
            Path(name).unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description="Allocate indivisible goods and audit the EF1 certificate.")
    commands = p.add_subparsers(dest='command', required=True)
    generate = commands.add_parser('allocate', help='allocate and emit a JSON certificate')
    generate.add_argument('instance', help='instance file, or - for standard input')
    generate.add_argument('-o','--output', default='-', help='certificate path (default stdout)')
    check = commands.add_parser('verify', help='independently replay and check a certificate')
    check.add_argument('instance')
    check.add_argument('certificate')
    replay = commands.add_parser('replay', help='explain verified ownership and utility changes')
    replay.add_argument('instance')
    replay.add_argument('certificate')
    replay.add_argument('--step', type=int, help='show one event (numbered from 1)')
    args = p.parse_args(argv)
    try:
        if args.command != 'allocate' and args.instance == args.certificate == '-':
            raise ValueError("only one input can use stdin")
        case = Instance.parse(read_json(args.instance))
        if args.command == 'allocate':
            from allocate import allocate
            cert = allocate(case)
            write_output(args.output,args.instance,json.dumps(cert,ensure_ascii=True,indent=2)+'\n')
        else:
            try:
                cert = read_json(args.certificate)
            except (ValueError, RecursionError) as exc:
                raise InvalidCertificate(str(exc)) from exc
            if args.command == 'replay':
                from replay import narrate
                sys.stdout.write(narrate(case, cert, args.step))
                return 0
            n = verify(case,cert)
            print(f"Verified {len(case.goods)} goods, {len(cert['steps'])} steps and {n} ordered EF1 comparisons.")
    except InvalidCertificate as exc:
        print(f"Invalid certificate: {exc}",file=sys.stderr)
        return 1
    except (ValueError, OSError, RecursionError) as exc:
        print(f"Input/output error: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
