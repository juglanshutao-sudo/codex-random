"""Prepare excerpts from the released audio for a small listening session."""
import argparse
import hashlib
import json
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCORE = json.loads((ROOT / 'score/bridge.json').read_text())
RATE = SCORE['rate']
TRACKS = {
    'mix': 'audio/bridge.wav', 'continuous': 'audio/controls/continuous-under-brush.flac',
    'remote': 'audio/controls/remote-brush.flac', 'cut': 'audio/stems/whistle-cut.flac',
}
GAPS = {name: (round(a * RATE), round(b * RATE)) for name, a, b, _ in SCORE['gaps']}
MARGIN = round(.8 * RATE)


def excerpt(condition, gap):
    source = ROOT / TRACKS[condition]
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(source), '-f', 's16le', '-'])
    lo, hi = GAPS[gap]
    pcm = np.frombuffer(raw, '<i2')[lo - MARGIN:hi + MARGIN].copy()
    fade = np.linspace(0, 1, round(.025 * RATE))
    pcm[:len(fade)] = np.rint(pcm[:len(fade)] * fade)
    pcm[-len(fade):] = np.rint(pcm[-len(fade):] * fade[::-1])
    assert len(pcm) == hi - lo + 2 * MARGIN
    return pcm


def write_wav(path, pcm):
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        out.writeframes(pcm.astype('<i2').tobytes())


def joined(clips):
    silence = np.zeros(round(.78 * RATE), '<i2')
    return np.concatenate([part for pcm in clips for part in (pcm, silence)][:-1])


def compare(gap, destination):
    if destination.exists():
        raise SystemExit(f'Output exists: {destination}')
    clips = [excerpt(name, gap) for name in TRACKS]
    write_wav(destination, joined(clips))
    a, b = GAPS[gap]
    rows = []
    for name, pcm in zip(TRACKS, clips):
        section = pcm[MARGIN:MARGIN + b - a]
        rows.append({'condition': name, 'gap_samples': len(section),
                     'sha256_gap_pcm': hashlib.sha256(section.tobytes()).hexdigest(),
                     'nonzero': int(np.count_nonzero(section))})
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gap', choices=GAPS)
    parser.add_argument('new_wav', type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.gap, args.new_wav), indent=2))
