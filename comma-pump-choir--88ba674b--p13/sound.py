"""Deterministic, additive vowel synthesis. Kept separate from the exact compiler."""
import csv
from fractions import Fraction
import wave

import numpy as np

from score import VOICES, ScoreError

RATE = 16000
# Formant centers approximate four different sustained vowels; wide peaks keep f0 clear.
FORMANTS = {'B': (480, 920), 'T': (550, 1480), 'A': (680, 1650), 'S': (760, 1200)}


def tone(voice, hz, frames):
    t = np.arange(frames) / RATE
    phase = 2 * np.pi * hz * t
    f1, f2 = FORMANTS[voice]
    wave_data = np.zeros(frames)
    for k in range(1, min(32, int(0.48 * RATE / hz)) + 1):
        f = k * hz
        weight = (1.0 + 2.4*np.exp(-((f-f1)/175)**2) + 1.6*np.exp(-((f-f2)/250)**2))/k**1.4
        wave_data += weight * np.sin(k*phase)
    attack = np.minimum(1, t / 0.060)
    release = np.minimum(1, (frames-1-np.arange(frames)) / (0.095*RATE))
    breath = 0.94 + 0.06*np.sin(2*np.pi*1.08*t)
    peak = np.max(np.abs(wave_data))
    return 0.78 * wave_data / max(peak, 1e-12) * np.sin(attack*np.pi/2)**2 * np.sin(release*np.pi/2)**2 * breath


def wav(path, arr):
    with wave.open(str(path), 'wb') as out:
        out.setparams((arr.shape[1] if arr.ndim == 2 else 1, 2, RATE, 0, 'NONE', 'not compressed'))
        out.writeframes(np.rint(np.clip(arr, -1, 1)*32767).astype('<i2').tobytes())


def frame_grid(score):
    chords = list(score.chords.values())
    unit = Fraction(60 * RATE) / score.tempo
    boundaries = [round(c.start * unit) for c in chords]
    boundaries.append(round((chords[-1].start+chords[-1].beats)*unit))
    if boundaries[-1] > 180*RATE:
        raise ScoreError('audio export supports up to 180 seconds per score')
    for idx, (a, b) in enumerate(zip(boundaries, boundaries[1:])):
        if b-a < RATE//50:
            raise ScoreError(f'line {chords[idx].line}: audio needs at least 20 ms per chord')
    for chord in chords:
        for voice in VOICES:
            if not 24 <= score.hz[f'{chord.name}.{voice}'] <= 3500:
                raise ScoreError(f'line {chord.line}: audio supports 24–3500 Hz fundamentals')
    return chords, boundaries


def voice_track(score, chords, boundaries, voice):
    track = np.empty(boundaries[-1])
    start = 0
    for i, chord in enumerate(chords):
        name = f'{chord.name}.{voice}'
        if i+1 < len(chords) and (name, f'{chords[i+1].name}.{voice}') in score.holds:
            continue
        a, b = boundaries[start], boundaries[i+1]
        track[a:b] = tone(voice, float(score.hz[name]), b-a)
        start = i + 1
    return track


def render(score, directory):
    chords, boundaries = frame_grid(score)
    mix = np.zeros((boundaries[-1], 2))
    for voice, pan in zip(VOICES, (0.38, 0.72, 0.25, 0.58)):
        track = voice_track(score, chords, boundaries, voice)
        wav(directory / f'{voice}.wav', track)
        mix += track[:, None] * np.array([np.cos(pan*np.pi/2), np.sin(pan*np.pi/2)]) / 3.1
    wav(directory / 'mix.wav', mix)
    with (directory / 'notes.tsv').open('w', encoding='utf-8', newline='') as out:
        rows = csv.writer(out, delimiter='\t', lineterminator='\n')
        rows.writerow(('chord','source_line','beat','beats','voice','pitch','attack','chord_weight','relative_to_first_B','hz_exact','hz','start_frame','end_frame'))
        base = score.hz[f'{chords[0].name}.B']
        for i, chord in enumerate(chords):
            for voice in VOICES:
                key = f'{chord.name}.{voice}'
                tied = i > 0 and (f'{chords[i-1].name}.{voice}', key) in score.holds
                hz = score.hz[key]
                rows.writerow((chord.name, chord.line, chord.start+1, chord.beats, voice, chord.pitch[voice],
                               'held' if tied else 'attack', chord.ratios[voice], hz/base, hz, f'{float(hz):.6f}',
                               boundaries[i], boundaries[i+1]))
