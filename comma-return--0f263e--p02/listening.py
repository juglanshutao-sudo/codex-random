"""Export matched mono PCM performances, with phase-continuous shared notes."""
from array import array
import csv
import hashlib
import math
from pathlib import Path
import sys
import wave
from experiment import dump
from tuning import solve

RATE = 22050
CHORD_FRAMES = 11025
RAMP = 220
PARTIALS = (1., 0.34, 0.18, 0.11, 0.07, 0.045)


def note_spans(chords, result):
    active, finished = {}, []
    for t, (chord, entry) in enumerate(zip(chords, result['note_table'])):
        first_frame = t * CHORD_FRAMES
        for pc in sorted(active.keys()-set(chord.pcs)):
            finished.append(active.pop(pc))
        for pc, note in zip(chord.pcs, entry['notes']):
            if pc in active:
                if abs(active[pc]['offset_cents']-note['offset_cents']) > 1e-7:
                    raise ArithmeticError('a held note changed pitch')
                active[pc]['end_frame'] = first_frame+CHORD_FRAMES
                continue
            midi = 60+pc  # C4–B4 in every chord, including inversions.
            hz = 440. * 2 ** ((midi-69 + note['offset_cents']/100.)/12.)
            active[pc] = dict(note=note['pc'], midi=midi, start_frame=first_frame,
                              end_frame=first_frame+CHORD_FRAMES, offset_cents=note['offset_cents'], hz=hz)
    return sorted(finished+list(active.values()), key=lambda n: (n['start_frame'], n['midi']))


def pcm(spans, frames):
    mix = [0.] * frames
    gain = 0.26 / sum(PARTIALS)
    for note in spans:
        start, stop = note['start_frame'], note['end_frame']
        step = 2 * math.pi * note['hz'] / RATE
        for i in range(stop-start):
            level = min(1., i/RAMP, (stop-start-1-i)/RAMP)
            phase = step*i
            sample = sum(a*math.sin(h*phase) for h, a in enumerate(PARTIALS, 1))
            mix[start+i] += gain * level * sample
    samples = array('h', (round(x*32767) for x in mix))
    if sys.byteorder != 'little':
        samples.byteswap()
    return samples.tobytes()


def render_pair(chords, budget, anchor, output):
    out = Path(output)
    results = {mode:solve(chords, budget, mode, anchor) for mode in ('fixed', 'adaptive')}
    out.mkdir(parents=True, exist_ok=True)
    frames = len(chords)*CHORD_FRAMES
    record = dict(score=[c.name for c in chords], budget_cents=budget, anchor_event=anchor+1,
                  sample_rate=RATE, chord_frames=CHORD_FRAMES, frames=frames,
                  ramp_frames=RAMP, partials=PARTIALS, note_gain=0.26,
                  reference_hz=440., register='MIDI 60..71', modes={})
    for mode, result in results.items():
        spans = note_spans(chords, result)
        with (out/(mode+'-notes.csv')).open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=spans[0].keys())
            writer.writeheader()
            writer.writerows(spans)
        path = out/(mode+'.wav')
        with wave.open(str(path), 'wb') as f:
            f.setparams((1, 2, RATE, frames, 'NONE', 'not compressed'))
            f.writeframes(pcm(spans, frames))
        record['modes'][mode] = dict(attacks=len(spans), worst_cents=result['metrics']['worst_cents'],
                                      wav_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    dump(out/'render.json', record)
    return record
