#!/usr/bin/env python3
"""Offline rehearsal CLI."""
import argparse
from pathlib import Path
import shutil
import sys
import tempfile

from score import compile_score, Conflict, describe, ScoreError


def main():
    parser = argparse.ArgumentParser(description='Comma Pump Choir · exact SATB rehearsal')
    sub = parser.add_subparsers(dest='action', required=True)
    for action, helptext in [('check','compile and explain the first contradiction'), ('render','export rehearsal WAVs and exact pitch table'), ('release','comment out one hold and write a revised score')]:
        cmd = sub.add_parser(action, help=helptext)
        cmd.add_argument('score', type=Path)
        if action == 'release':
            cmd.add_argument('line', type=int, help='source line of hold to release')
        if action != 'check':
            cmd.add_argument('-o','--output', required=True, type=Path)
    opts = parser.parse_args()
    try:
        source = opts.score.read_text(encoding='utf-8')
        if opts.action == 'release':
            lines = source.splitlines(keepends=True)
            index = opts.line - 1
            if not 0 <= index < len(lines) or lines[index].split()[:1] != ['hold']:
                raise ScoreError(f'line {opts.line} is not an active hold')
            lines[index] = '# released: ' + lines[index]
            with opts.output.open('x', encoding='utf-8') as out:
                out.write(''.join(lines))
            print(f'released hold L{opts.line}, saved {opts.output}. Run check on the revised score.')
            return 0
        score = compile_score(source)
        if opts.action == 'render':
            from sound import render
            if opts.output.exists():
                raise ScoreError(f'output already exists: {opts.output}. Choose a new directory')
            staging = Path(tempfile.mkdtemp(prefix='.choir-', dir=opts.output.parent))
            try:
                render(score, staging)
                (staging / 'score.choir').write_text(source, encoding='utf-8')
                staging.rename(opts.output)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)
            print(f'saved mix.wav, B/T/A/S.wav, notes.tsv and score.choir in {opts.output}')
        else:
            first, last = next(iter(score.chords)), next(reversed(score.chords))
            a, b = score.hz[f'{first}.B'], score.hz[f'{last}.B']
            print(f'{len(score.chords)} chords, {score.tempo} BPM. Bass {first} = {a} Hz, {last} = {b} Hz. Last/first = {b/a}.')
        return 0
    except Conflict as exc:
        print(describe(exc), file=sys.stderr)
        return 2
    except (ScoreError, OSError, UnicodeError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
