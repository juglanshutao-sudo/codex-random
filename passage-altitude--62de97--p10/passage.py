"""Passage Altitude · a stereo journey along a mountain profile."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

import numpy as np

from terrain import landscape, landmarks, load_profile

RATE = 22050
TAU = 2 * np.pi


def place(signal, pan):
    angle = (pan + 1) * np.pi/4
    return np.column_stack((signal*np.cos(angle), signal*np.sin(angle)))


def motif(t, kind):
    """Ascending clear glass; descending, hollow struck wood."""
    crest = kind == "summit"
    notes = [587.33, 880.0, 1174.66] if crest else [392.0, 293.66, 196.0]
    sound = np.zeros_like(t)
    for i, f in enumerate(notes):
        u = np.maximum(0, t - i*0.116)
        env = (1-np.exp(-u*130)) * np.exp(-u*(5.2 if crest else 8.8))
        voice = np.sin(TAU*f*u) + .30*np.sin(TAU*f*(2.71 if crest else 1.48)*u)
        sound += env*voice
    return sound*.16


def audition_cues(folder, cues, first, count):
    """Play the selected landmark phrases in isolation, each in a two-second slot."""
    if first < 1 or not 1 <= count <= 32 or first > len(cues):
        raise ValueError("audition needs an existing first landmark and a count from 1 to 32")
    selected = cues[first-1:first-1+count]
    slot = 2 * RATE
    time = np.arange(slot) / RATE
    with wave.open(str(folder/'audition.wav'), 'wb') as wav, (folder/'audition.csv').open('w', newline='') as stream:
        wav.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
        table = csv.writer(stream)
        table.writerow(['landmark', 'journey_frame', 'audition_frame', 'kind', 'distance_m'])
        for number, (frame, event) in enumerate(selected):
            sound = motif(time, event.kind)
            sound[time >= 1.35] = 0
            pcm = place(sound, -.46 if event.kind == 'col' else .46)
            wav.writeframes(np.rint(pcm*32767).astype('<i2').tobytes())
            table.writerow([first+number, frame, number*slot, event.kind, event.distance])


def render(folder, x, z, seconds, relief, audition=None):
    """Render the continuous aerophone, low pedal and distinct landmark phrases."""
    events = landmarks(x,z,relief)
    frames = round(seconds*RATE)
    seconds = frames/RATE
    # Allow each final contour note to decay after arrival at the last coordinate.
    lead, tail = .20, 1.30
    travel = seconds-lead-tail
    cues = [(round((lead + e.distance/x[-1]*travel)*RATE), e) for e in events]
    if audition is not None:
        audition_cues(folder, cues, *audition)
    gaps = [b[0] - a[0] for a, b in zip(cues, cues[1:])]
    peak = power = phase = 0.0
    last = frames-1
    with wave.open(str(folder/'journey.wav'), 'wb') as wav:
        wav.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
        for start in range(0, frames, 8192):
            idx = np.arange(start, min(start+8192, frames))
            t = idx/RATE
            distance = np.clip((t-lead)/travel,0,1)*x[-1]
            height = np.interp(distance,x,z)
            # Equal spatial support at any sampling density (1% route radius).
            window = x[-1]*.01
            xa = np.maximum(0, distance-window)
            xb = np.minimum(x[-1],distance+window)
            grade = (np.interp(xb,x,z)-np.interp(xa,x,z))/(xb-xa)
            tilt = np.tanh(grade*9)
            altitude = (height-min(z))/max(50.,np.ptp(z))
            # Pentatonic pitch centres with a small continuous bend inside each step.
            level = np.clip(altitude*4,0,4)
            semitones = np.interp(level,[0,1,2,3,4],[0,3,5,7,10])
            hz = 146.83*2**(semitones/12)
            phases = phase + np.cumsum(hz/RATE)
            phase = phases[-1] % 1
            reed = (.13*np.sin(TAU*phases) + (.014+.017*(tilt+1))*np.sin(2*TAU*phases))
            reed *= .90+.10*np.sin(TAU*.34*t)
            stereo = place(reed, .76*tilt)
            drone = .051*np.sin(TAU*73.415*t)+.027*np.sin(TAU*110*t+.4*np.sin(.9*t))
            stereo += place(drone, -.22)
            for onset, event in cues:
                if onset <= idx[-1] and onset + int(1.35*RATE) > idx[0]:
                    u = (idx-onset)/RATE
                    sound = motif(u,event.kind)
                    sound[u>=1.35] = 0
                    stereo += place(sound, -.46 if event.kind=='col' else .46)
            envelope = np.minimum(1, idx/(.14*RATE))*np.minimum(1,(last-idx)/(.38*RATE))
            # Smooth soft limiting also handles tightly clustered landmarks in custom routes.
            stereo = .9*np.tanh(stereo/.90)*envelope[:,None]
            peak = max(peak,float(np.max(abs(stereo))))
            power += float(np.sum(stereo**2))
            wav.writeframes(np.rint(stereo*32767).astype('<i2').tobytes())
    with (folder/'profile.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['distance_m','height_m']); w.writerows(zip(x,z))
    with (folder/'landmarks.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['sample','seconds','kind','distance_m','height_m'])
        for i,e in cues:
            w.writerow([i,f'{i/RATE:.6f}',e.kind,e.distance,e.height])
    return dict(sample_rate_hz=RATE,frames=frames,channels=2,relief_m=relief,landmarks=len(events),
                overlapping_neighbors=sum(gap < 1.35*RATE for gap in gaps),
                minimum_onset_gap_frames=min(gaps, default=None),
                peak=round(peak,6),rms=round(math.sqrt(power/(frames*2)),6),
                wav_sha256=hashlib.sha256((folder/'journey.wav').read_bytes()).hexdigest())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path,help='new directory for this journey')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--seed',type=int,default=61)
    group.add_argument('--profile',type=Path,help='CSV with distance_m,height_m')
    p.add_argument('--seconds',type=float,default=18,help='whole piece, 4 to 180 seconds')
    p.add_argument('--relief',type=float,default=25,help='minimum reversal in vertical metres')
    p.add_argument('--audition', nargs=2, type=int, metavar=('FIRST','COUNT'),
                   help='also render up to 32 isolated motifs, starting at this one-based landmark')
    a=p.parse_args()
    try:
        if not 4 <= a.seconds <= 180: raise ValueError('duration must be 4 to 180 seconds')
        if a.output.exists(): raise ValueError('choose a new output directory')
        x,z=load_profile(a.profile) if a.profile else landscape(a.seed)
        with TemporaryDirectory(dir=a.output.parent) as temporary:
            dest=Path(temporary)/'render'
            dest.mkdir()
            info=render(dest,x,z,a.seconds,a.relief,a.audition)
            info['source'] = 'profile.csv' if a.profile else {'seed':a.seed}
            (dest/'record.json').write_text(json.dumps(info,indent=2)+'\n')
            dest.rename(a.output)
        print(json.dumps(info,indent=2))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        p.exit(2, f'passage: {exc}\n')


if __name__ == '__main__':
    main()
