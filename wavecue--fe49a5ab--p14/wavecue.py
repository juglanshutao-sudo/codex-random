"""Find musical sample-loop cuts inside two inclusive frame windows."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

from audition import audition
from pcm import decode, encode
from search import render, seam, select


def window(value):
    try:
        a, b = value.split(':')
        return int(a), int(b)
    except ValueError as error:
        raise argparse.ArgumentTypeError('use inclusive frame numbers FIRST:LAST') from error


def cut(args, raw, source):
    dest = args.output
    if dest.exists() or dest.is_symlink():
        raise ValueError(f'output already exists: {dest}')
    a, b, search = select(source, args.start, args.end, args.fade, args.floor_db)
    result = render(source, a, b, args.fade)
    data = encode(result)
    report = dict(format='wavecue/1', input=dict(filename=args.input.name, sha256=sha256(raw).hexdigest(),
                  frames=len(source.samples), rate_hz=source.rate, channels=source.channels, bits=source.width*8),
                  windows_inclusive=dict(start=args.start, end=args.end), floor_dbfs=args.floor_db,
                  source_start=a, source_end_exclusive=b, crossfade_frames=args.fade, search=search,
                  raw_seam=seam(source.samples[a:b]), exported_seam=seam(result.samples),
                  output=dict(file='loop.wav', frames=len(result.samples), sha256=sha256(data).hexdigest()))
    # Publish a fully populated bundle in one rename on the destination filesystem.
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix='.wavecue-') as tmp:
        bundle = Path(tmp)/'bundle'
        bundle.mkdir()
        (bundle/'loop.wav').write_bytes(data)
        (bundle/'ledger.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
        os.rename(bundle, dest)
    print(f'[{a}, {b})  |  {len(result.samples)} frames at {source.rate} Hz  |  {dest}/loop.wav')


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest='command', required=True)
    info = cmds.add_parser('info', help='read the sample format and valid frame range')
    info.add_argument('input', type=Path)
    run = cmds.add_parser('cut', help='choose boundaries and write a new WAV + JSON directory')
    run.add_argument('input', type=Path)
    run.add_argument('--start', type=window, required=True, metavar='FIRST:LAST')
    run.add_argument('--end', type=window, required=True, metavar='FIRST:LAST')
    run.add_argument('--fade', type=int, default=0, metavar='FRAMES')
    run.add_argument('--floor-db', type=float, default=-72, help='minimum local AC RMS in dBFS')
    run.add_argument('-o', '--output', type=Path, required=True, help='new bundle directory')
    hear = cmds.add_parser('audition', help='verify a bundle against its source and render repeated cycles')
    hear.add_argument('input', type=Path, help='original source WAV')
    hear.add_argument('bundle', type=Path, help='directory with loop.wav and ledger.json')
    hear.add_argument('--cycles', type=int, default=8)
    hear.add_argument('-o', '--output', type=Path, required=True, help='new repeated WAV file')
    args = cli.parse_args(argv)
    try:
        raw = args.input.read_bytes()
        clip = decode(raw)
        if args.command == 'info':
            print(f'{len(clip.samples)} frames  |  {clip.rate} Hz  |  {clip.width*8}-bit PCM  |  {clip.channels} channels')
        elif args.command == 'audition':
            report = audition(raw, clip, args.bundle, args.cycles, args.output)
            print(json.dumps(report, indent=2, allow_nan=False))
        else:
            cut(args, raw, clip)
    except (ValueError, OSError, OverflowError) as error:
        cli.exit(2, f'wavecue: {error}\n')


if __name__ == '__main__':
    main()
