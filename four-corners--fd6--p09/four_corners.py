#!/usr/bin/env python3
"""Print, sequence or synthesize the original four-shape tune Four Corners."""
import argparse
import os
from pathlib import Path
import tempfile
from music import KEYS, PARTS, load_score


def bounded(value, low, high):
    x = int(value)
    if not low <= x <= high:
        raise argparse.ArgumentTypeError(f'must be from {low} through {high}')
    return x


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='mode', required=True)
    for mode, help_text in [('score','engrave the full two-page PDF'),
                            ('audio','synthesize a stereo PCM WAV practice track'),
                            ('midi','write a multitrack Standard MIDI File'),
                            ('rehearse','loop a guided part and its open seat as one stereo WAV')]:
        sp = commands.add_parser(mode,help=help_text)
        sp.add_argument('output', type=Path, help='destination file')
        sp.add_argument('--tonic', choices=KEYS, default='G3', help='sounding scale degree 1 (default G3)')
        sp.add_argument('--bpm', type=lambda v: bounded(v,40,180), default=96,
                        help='quarter notes per minute, 40–180 (default 96)')
        if mode != 'score':
            rehearsal = mode == 'rehearse'
            sp.add_argument('--part', choices=PARTS if rehearsal else ('square',*PARTS),
                            required=rehearsal, default=None if rehearsal else 'square',
                            help='your singing part' if rehearsal else 'ensemble or single line')
            sp.add_argument('--from-bar', type=lambda v: bounded(v,1,16), default=5 if rehearsal else 1,
                            help='first included bar (default %(default)s)')
            sp.add_argument('--to-bar', type=lambda v: bounded(v,1,16), default=9 if rehearsal else 16,
                            help='last included bar (default %(default)s)')
        if mode == 'rehearse':
            sp.add_argument('--passes', choices=('exchange','guided','open'), default='exchange',
                            help='exchange alternates a prominent guide voice and a pass with it omitted')
            sp.add_argument('--cycles', type=lambda v: bounded(v,1,8), default=1,
                            help='repeat the selected pass or exchange 1–8 times, with a fresh count-in each pass')
        if mode == 'audio':
            sp.add_argument('--cues', action=argparse.BooleanOptionalAction, default=None,
                            help='give first pitch and a bar of beats, plus a re-entry cue in named parts (default on for named parts)')
    a = p.parse_args()
    if a.mode != 'score' and a.from_bar > a.to_bar:
        p.error('--from-bar must be at or before --to-bar')
    bars = load_score()
    temp = None
    try:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=a.output.parent, delete=False) as handle:
            temp = Path(handle.name)
        if a.mode == 'score':
            from engraving import make_pdf
            make_pdf(temp,bars,a.tonic,a.bpm)
        elif a.mode == 'audio':
            from synthesis import render, write_wave
            cues = a.part != 'square' if a.cues is None else a.cues
            write_wave(temp,render(bars,a.tonic,a.bpm,a.part,a.from_bar,a.to_bar,cues))
        elif a.mode == 'rehearse':
            from synthesis import write_rehearsal
            write_rehearsal(temp,bars,a.tonic,a.bpm,a.part,a.from_bar,a.to_bar,a.passes,a.cycles)
        else:
            from synthesis import write_midi
            write_midi(temp,bars,a.tonic,a.bpm,a.part,a.from_bar,a.to_bar)
        os.replace(temp,a.output)
    except (OSError, ValueError) as e:
        p.exit(1,f'{p.prog}: {e}\n')
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    print(a.output)


if __name__ == '__main__':
    main()
