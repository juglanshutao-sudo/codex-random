"""Score to sample-accurate, lossless stereo recording, stems and listening cards."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

RATE = 24000
ROOT = Path(__file__).resolve().parent
NAMES = ('a', 'b')
# Partial ratio, relative attack strength and relative decay.
VOICES = {
    'felt': ((1, 1, 1.4), (2.01, .23, 4), (3.92, .16, 9)),
    'reed': ((1, 1, .9), (2, .13, 2.5), (3, .28, 3), (5, .09, 7)),
    'brass': ((1, 1, 1.2), (2, .44, 3), (3, .26, 5), (4.04, .14, 9)),
    'glass': ((1, 1, .8), (2.76, .21, 2.9), (4.08, .12, 6)),
    'plain': ((1, 1, .5),)
}


def number(value, lower, upper, label, integer=False):
    if type(value) not in (int, float) or not math.isfinite(value) or not lower <= value <= upper or (integer and type(value) is not int):
        raise ValueError(f'{label} requires {"integer" if integer else "number"} in [{lower}, {upper}]')
    return value


def vector(value, n, label):
    if not isinstance(value, list) or (n is not None and len(value) != n) or not value:
        raise ValueError(f'invalid list: {label}')
    return value


def named(item):
    if not isinstance(item, dict) or not isinstance(item.get('name'), str) or not item['name'].strip():
        raise ValueError('every movement and phrase needs a name')


def validate(score):
    if not isinstance(score, dict) or score.get('sample_rate') != RATE:
        raise ValueError('score requires sample_rate 24000')
    if not isinstance(score.get('title'), str) or not score['title'].strip():
        raise ValueError('missing score title')
    found = 0
    total_seconds = 0
    for movement in vector(score.get('movements'), 3, 'movements'):
        named(movement)
        total_seconds += number(movement.get('pause_after_s'), 0, 4, 'pause')
        for phrase in vector(movement.get('phrases'), None, 'phrases'):
            named(phrase)
            n = number(phrase.get('cycles'), 2, 64, 'cycles', True)
            if phrase.get('voice') not in VOICES:
                raise ValueError('unknown voice')
            for key, lo, hi in [('slot_ms', 90, 300), ('interval', 0, 18), ('level', .05, .9)]:
                for v in vector(phrase.get(key), 2, key):
                    number(v, lo, hi, key)
            for v in vector(phrase.get('roots'), None, 'roots'):
                number(v, 40, 72, 'root MIDI', True)
            pedals = phrase.get('pedals')
            if not isinstance(pedals, list):
                raise ValueError('pedals must be a list')
            for v in pedals:
                number(v, 0, n-1, 'pedal cycle', True)
            total_seconds += sum(phrase['slot_ms']) / 2 * n * .004
            total_seconds += number(phrase.get('breath_before_s', 0), 0, 4, 'breath')
            if phrase['name'] == score.get('control_phrase'):
                found += 1
                if n != 16 or phrase['voice'] != 'plain' or phrase['slot_ms'] != [120,120] or phrase['interval'] != [12,12] or phrase['roots'] != [57] or pedals or phrase['level'][0] != phrase['level'][1] or phrase.get('breath_before_s', 0) < .65:
                    raise ValueError('control phrase requires 16 dry constant cycles, 120 ms, 12 semitones, MIDI root 57 (220 Hz) and a 0.65 s lead-in')
    if found != 1 or total_seconds > 150:
        raise ValueError('require exactly one control phrase and at most 150 seconds')


def interpolate(pair, ratio):
    return pair[0] + (pair[1] - pair[0]) * ratio


def events(score):
    rows, cues = [], []
    cursor = 0
    for m, movement in enumerate(score['movements'], 1):
        for phrase in movement['phrases']:
            cursor += round(RATE * phrase.get('breath_before_s', 0))
            first = cursor
            n = phrase['cycles']
            for cycle in range(n):
                progress = cycle / (n-1)
                step = round(interpolate(phrase['slot_ms'], progress) * RATE / 1000)
                interval = interpolate(phrase['interval'], progress)
                root = phrase['roots'][cycle % len(phrase['roots'])]
                level = interpolate(phrase['level'], progress)
                for slot, stream in enumerate(('a','b','a')):
                    plain = phrase['voice'] == 'plain'
                    duration = round(.078 * RATE) if plain else round(step * (.76, .83, .67)[slot])
                    accent = 1 if plain else (1, .88, .77)[slot] * (1, .87, .92, .83)[cycle % 4]
                    hz = 440 * 2 ** ((root - 69 + (interval if stream == 'b' else 0)) / 12)
                    rows.append(dict(movement=m, phrase=phrase['name'], cycle=cycle+1, slot=slot+1, stream=stream, voice=phrase['voice'], onset_frame=cursor+step*slot, duration_frames=duration, slot_frames=step, frequency_hz=hz, level=level*accent, pedal=(cycle in phrase['pedals'] and slot == 0)))
                cursor += 4*step
            cues.append(dict(movement=m, movement_name=movement['name'], phrase=phrase['name'], start_frame=first, end_frame=cursor))
        cursor += round(movement['pause_after_s'] * RATE)
    return rows, cues, cursor


def envelope(t, length, attack, release):
    return np.sin(.5*np.pi*np.minimum(1, t/attack))**2 * np.sin(.5*np.pi*np.minimum(1, np.maximum(0, length-t)/release))**2


def strike(row):
    size = row['duration_frames']
    t = np.arange(size)/RATE
    length = (size-1)/RATE
    phase = 2*np.pi*row['frequency_hz']*t
    wave = np.zeros(size)
    for multiplier, strength, decay in VOICES[row['voice']]:
        wave += strength*np.sin(phase*multiplier)*np.exp(-decay*t/length)
    return .73*row['level']*wave*envelope(t, length, .006, .016)


def lay(target, start, wave, left, right):
    end = min(len(target), start+len(wave))
    if end > start:
        target[start:end,0] += left*wave[:end-start]
        target[start:end,1] += right*wave[:end-start]


def synth(rows, frames):
    buses = {name:np.zeros((frames,2), dtype='float32') for name in NAMES}
    for row in rows:
        bus = buses[row['stream']]
        start = row['onset_frame']
        wave = strike(row)
        lay(bus, start, wave, 1, 1)
        if row['voice'] != 'plain':
            # The same two reflections for A and B; no per-stream panning.
            lay(bus, start+round(.021*RATE), wave, .13, .025)
            lay(bus, start+round(.039*RATE), wave, .035, .11)
        if row['pedal']:
            t = np.arange(round(.59*RATE))/RATE
            phase = 2*np.pi*row['frequency_hz']*.5*t
            swell = envelope(t, t[-1], .068, .16)*np.exp(-3.1*t)
            body = .26*row['level']*swell
            lay(bus, start, body*(np.sin(phase)+.17*np.sin(2*phase)), .92, 1)
    return {name:np.rint(bus*24576).astype(np.int32) for name,bus in buses.items()}


def flac(path, signal):
    if np.abs(signal).max() > 32766:
        raise ValueError('peak exceeds PCM headroom')
    cmd = ['ffmpeg','-nostdin','-v','error','-f','s16le','-ar',str(RATE),'-ac','2','-i','pipe:0','-c:a','flac','-flags','+bitexact','-fflags','+bitexact',str(path)]
    subprocess.run(cmd, input=signal.astype('<i2').tobytes(), check=True)


def table(path, rows):
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def render(score, dest):
    validate(score)
    rows, cues, frames = events(score)
    buses = synth(rows, frames)
    mix = buses['a'] + buses['b']
    flac(dest/'one-ear-two-lines.flac', mix)
    for name,bus in buses.items():
        flac(dest/f'stem-{name}.flac', bus)
    table(dest/'events.csv', rows)
    table(dest/'cues.csv', cues)
    cards = dest/'cards'
    cards.mkdir()
    cue = next(x for x in cues if x['phrase'] == score['control_phrase'])
    begin, end = cue['start_frame'], cue['end_frame']
    original = [r for r in rows if r['phrase'] == cue['phrase']]
    for name,bus in buses.items():
        flac(cards/f'fast-{name}.flac', bus[begin:end])
    for tempo, step_ms, count in [('fast',120,16),('slow',160,12)]:
        step = round(step_ms*RATE/1000)
        for gap in (2,12):
            card = []
            for c in range(count):
                for s, event in enumerate(original[:3]):
                    hz = original[0]['frequency_hz'] * (2**(gap/12) if s == 1 else 1)
                    card.append(dict(event, onset_frame=(c*4+s)*step, frequency_hz=hz))
            parts = synth(card, end-begin)
            combined = parts['a'] + parts['b']
            if tempo == 'fast' and gap == 12 and not np.array_equal(combined, mix[begin:end]):
                raise ValueError('controlled passage does not equal the master excerpt')
            flac(cards/f'{tempo}-{gap:02d}.flac', combined)
    print(f'{len(rows)} attacks, {frames} frames, {frames/RATE:.3f} seconds')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--score',type=Path,default=ROOT/'score.json')
    parser.add_argument('--out',type=Path,required=True,help='new output directory')
    args = parser.parse_args()
    try:
        if args.out.exists():
            raise ValueError('output path exists; choose a new directory')
        score = json.loads(args.score.read_text(encoding='utf-8'))
        with TemporaryDirectory(dir=args.out.parent) as temp:
            staged = Path(temp)/'album'
            staged.mkdir()
            render(score, staged)
            os.rename(staged, args.out)
    except (ValueError, OSError, TypeError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'render: {exc}\n')


if __name__ == '__main__':
    main()
