#!/usr/bin/env python3
"""Compare the sounding and printed tie chains stored in a MusicXML score."""

import argparse
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile, is_zipfile

from ledger import audit

MAX_SCORE = 32 * 1024 * 1024


def parse(stream, maximum):
    data = stream.read(maximum + 1)
    if len(data) > maximum:
        raise ValueError(f'XML exceeds {maximum} bytes')
    return ET.fromstring(data)


def score_file(path):
    if not is_zipfile(path):
        with path.open('rb') as stream:
            return parse(stream, MAX_SCORE)
    with ZipFile(path) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())):
            raise ValueError('ambiguous duplicate archive member')
        with archive.open('META-INF/container.xml') as stream:
            manifest = parse(stream, 256 * 1024)
        rootfile = manifest.find('./{*}rootfiles/{*}rootfile')
        path = rootfile.get('full-path', '') if rootfile is not None else ''
        if ('\\' in path or ':' in path or any(s in ('', '.', '..') for s in path.split('/'))):
            raise ValueError('invalid container rootfile path')
        with archive.open(path) as stream:
            return parse(stream, MAX_SCORE)


def positive(number):
    n = int(number)
    if n < 1:
        raise argparse.ArgumentTypeError('must be positive')
    return n


def show(report):
    locations = report['locations']

    def label(ref):
        n = locations[ref]
        voice = n['voice'] or '?'
        return (f"{ref} [bar {n['measure']} +{n['quarter']}q, "
                f"{n['pitch']}, v{voice}/s{n['staff']}]")

    print(f"Tie Ledger  |  written score  |  repeat pass {report['playback_pass']}")
    for part, data in report['parts'].items():
        print(f"  {part} · {data['measures']} measures · {data['notes']} notes/rests")
    print(f"\nChains ({len(report['chains'])})")
    for chain in report['chains']:
        route = ' → '.join(label(ref) for ref in chain['notes'])
        print(f"  {chain['channel']:5} {chain['status']:9}  {route}")
        if chain['waypoints']:
            print('        engraving continuation: ' + ', '.join(map(label, chain['waypoints'])))
    print(f"\nChannel comparison ({len(report['comparison'])} linked pairs)")
    for pair in report['comparison']:
        print(f"  {pair['status']:12} {pair['start']} → {pair['stop']} "
              f"(sound {pair['sound']}, print {pair['print']})")
    for special in report['special']:
        print(f"  {special['kind']:12} {label(special['at'])}  [print]")
    print(f"\nFindings ({len(report['findings'])})")
    for finding in report['findings']:
        candidates = ', '.join(finding['candidates'])
        print(f"  {finding['severity'].upper()} {finding['code']} ({finding['channel']}) "
              f"{label(finding['at'])}: {finding['message']}" + (f" [{candidates}]" if candidates else ''))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('score', type=Path, help='partwise .musicxml, .xml or compressed .mxl')
    parser.add_argument('--json', action='store_true', help='write the structured report to stdout')
    parser.add_argument('--strict', action='store_true', help='also return 1 for editorial review findings')
    parser.add_argument('--pass', dest='playback_pass', type=positive, default=1,
                        help='select explicit sound tie time-only markers for this repeat pass (default 1)')
    args = parser.parse_args()
    try:
        report = audit(score_file(args.score), args.playback_pass)
    except (OSError, ValueError, ET.ParseError, KeyError, BadZipFile, RuntimeError, NotImplementedError) as exc:
        message = str(exc)
        print(json.dumps(dict(error=message), ensure_ascii=False) if args.json else f'Tie Ledger: {message}',
              file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        show(report)
    return int(any(args.strict or f['severity'] == 'error' for f in report['findings']))


if __name__ == '__main__':
    raise SystemExit(main())
