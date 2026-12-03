#!/usr/bin/env python3
"""Offline rehearsal CLI."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import shutil
import sys
import tempfile

from repairs import guidance, options, release
from score import compile_score, Conflict, describe, ScoreError


@contextmanager
def output_directory(destination):
    if destination.exists():
        raise ScoreError(f'output already exists: {destination}. Choose a new directory')
    staging = Path(tempfile.mkdtemp(prefix='.choir-', dir=destination.parent))
    try:
        yield staging
        staging.rename(destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def main():
    parser = argparse.ArgumentParser(description='Comma Pump Choir · exact SATB rehearsal')
    sub = parser.add_subparsers(dest='action', required=True)
    commands = [('check','compile and explain the first contradiction'),
                ('render','export rehearsal WAVs and exact pitch table'),
                ('release','verify and save a score with one hold removed'),
                ('compare','audition whole-score verified single-hold repairs')]
    for action, helptext in commands:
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
            source = release(source, opts.line)
        try:
            score = compile_score(source)
        except Conflict as exc:
            attempts = options(source, exc)
            report = describe(exc) + '\n' + guidance(attempts)
            if opts.action == 'compare' and any(a.score is not None for a in attempts):
                from comparison import export
                with output_directory(opts.output) as staging:
                    export(source, report, attempts, staging)
                print(f'saved verified rehearsal choices and isolated WAVs in {opts.output}')
                return 0
            if opts.action == 'release':
                print(f'Releasing L{opts.line} leaves a conflict in the revised score:', file=sys.stderr)
            print(report, file=sys.stderr)
            return 2
        if opts.action == 'release':
            with opts.output.open('x', encoding='utf-8') as out:
                out.write(source)
            print(f'released hold L{opts.line}; whole score verified and saved in {opts.output}')
        elif opts.action == 'render':
            from sound import render
            with output_directory(opts.output) as staging:
                render(score, staging)
                (staging / 'score.choir').write_text(source, encoding='utf-8')
            print(f'saved mix.wav, B/T/A/S.wav, notes.tsv and score.choir in {opts.output}')
        elif opts.action == 'compare':
            raise ScoreError('this score already compiles; compare expects a conflicting score')
        else:
            first, last = next(iter(score.chords)), next(reversed(score.chords))
            a, b = score.hz[f'{first}.B'], score.hz[f'{last}.B']
            print(f'{len(score.chords)} chords, {score.tempo} BPM. Bass {first} = {a} Hz, {last} = {b} Hz. Last/first = {b/a}.')
        return 0
    except (ScoreError, OSError, UnicodeError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
