"""Render the score, its three chapters and an aligned focus excerpt."""
import argparse
import csv
import json
import subprocess
import tempfile
import wave
from dataclasses import asdict
from pathlib import Path

import numpy as np
from composition import RATE, compose

def key_sound(midi, hand, force, rng):
    t = np.arange(round(.43 * RATE)) / RATE
    f = 440 * 2 ** ((midi - 69) / 12)
    # Struck tine on wood. A short pitch bend and a slightly inharmonic upper
    # mode bring the attacks forward; the damped pitch carries the written line.
    phase = 2*np.pi*f*(t + .00024*(1-np.exp(-t/.012)))
    decay = (.070 if hand == 'A' else .079) * (.83 + force*.22)
    modes = (np.sin(phase) + .37*np.sin(phase*2.008)*np.exp(-t/.055)
             + .20*np.sin(phase*3.023)*np.exp(-t/.032))
    tine = modes * np.exp(-t / decay) * (1-np.exp(-t/.0017))
    n = rng.normal(size=len(t))
    edge = np.diff(n, prepend=n[0]) * np.exp(-t/.0046)
    wood = np.sin(2*np.pi*(100*t + .55*(1-np.exp(-t/.015)))) * np.exp(-t/.026)
    keyup = np.maximum(t - .039, 0)
    release = (t > .039) * np.sin(2*np.pi*1680*keyup) * np.exp(-keyup/.007)
    sound = force*(.49*tine + .12*edge + .17*wood + .045*release)
    sound[-240:] *= np.linspace(1,0,240)
    return sound

def mechanism(action, force, rng):
    length = {'bell':.78, 'return':.72, 'sheet':.48}[action]
    t = np.arange(round(length*RATE)) / RATE
    n = rng.normal(size=len(t))
    if action == 'bell':
        y = sum(amp*np.sin(2*np.pi*f*t)*np.exp(-t/dec)
                for f,amp,dec in ((1181,.37,.16),(2317,.13,.09),(3039,.15,.28)))
        y *= 1 - np.exp(-t/.0018)
    elif action == 'return':
        y = np.zeros(len(t))
        for j, sec in enumerate(np.geomspace(.009,.51,17)):
            age = np.maximum(0,t-sec)
            y += (t>sec)*np.exp(-age/.005)*(.16*n+.24*np.sin(2*np.pi*(385+j*25)*age))
        age = np.maximum(0,t-.55)
        y += (t > .55)*np.exp(-age/.038)*.63*np.sin(2*np.pi*84*age)
    else:
        smoothed = np.convolve(n, np.ones(9)/9,'same')
        y = smoothed * (.16 + .13*np.sin(2*np.pi*(8*t+5*t*t))) * np.sin(np.pi*t/length)**1.7
    y[-300:] *= np.linspace(1,0,300)
    return force*y

def pcm(y):
    return np.rint(y*32767).astype('<i2')

def wav(path, samples):
    with wave.open(str(path),'wb') as out:
        out.setparams((1, 2, RATE, len(samples), 'NONE', 'not compressed'))
        out.writeframes(samples.tobytes())

def mp3(path, samples):
    with tempfile.TemporaryDirectory() as temp:
        src = Path(temp)/'input.wav'
        wav(src, samples)
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(src),
                        '-map_metadata','-1','-codec:a','libmp3lame','-b:a','80k',str(path)],check=True)

def render(out):
    recording, score = out/'recording', out/'score'
    recording.mkdir(exist_ok=True, parents=True)
    score.mkdir(exist_ok=True, parents=True)
    events, info = compose()
    with (score/'events.csv').open('w', newline='', encoding='utf-8') as stream:
        rows = csv.DictWriter(stream, fieldnames=asdict(events[0]).keys(),lineterminator='\n')
        rows.writeheader()
        rows.writerows(asdict(e) for e in events)
    (score/'timeline.json').write_text(json.dumps(info,indent=2)+'\n')
    frames = int(round(info['duration']*RATE))
    tracks = {hand:np.zeros(frames) for hand in ('A','B','room')}
    for e in events:
        rng = np.random.default_rng(e.seed)
        sound = (key_sound(e.midi,e.hand,e.touch,rng) if e.action == 'key'
                 else mechanism(e.action,e.touch,rng))
        first = int(round(e.second*RATE))
        tracks[e.hand][first:first+len(sound)] += sound
    # Common short mono room for both desks. Keep the bus linear so that the
    # focus stems retain the exact levels and sum to the corresponding mix.
    for dry in tracks.values():
        original = dry.copy()
        for delay, gain in ((.016,.069),(.031,.048),(.057,.033)):
            n = round(delay*RATE)
            dry[n:] += gain*original[:-n]
    mix = sum(tracks.values())
    gain = .86 / np.max(np.abs(mix))
    master = pcm(mix * gain)
    wav(recording/'night-shift.wav', master)
    mp3(recording/'night-shift.mp3', master)
    def cut(start, end):
        return slice(round(start*RATE), round(end*RATE))
    for act in info['acts']:
        mp3(recording/f"act-{act['act']}.mp3", master[cut(act['start'],act['end'])])
    excerpt = cut(**info['focus'])
    mp3(recording/'focus-mix.mp3',master[excerpt])
    for hand in ('A','B'):
        mp3(recording/f'focus-{hand}.mp3',pcm(tracks[hand][excerpt]*gain))
    references = {}
    for name, samples in [('mix', master), ('A', pcm(tracks['A']*gain)), ('B', pcm(tracks['B']*gain))]:
        hi, lo = int(samples.argmax()), int(samples.argmin())
        references[name] = [[hi, int(samples[hi])], [lo, int(samples[lo])]]
    (score/'pcm-reference.json').write_text(json.dumps(references,indent=2)+'\n')
    for hand in ('A','B'):
        data = pcm(tracks[hand]*gain)
        subprocess.run(['ffmpeg','-loglevel','error','-y','-f','s16le','-ar',str(RATE),
                        '-ac','1','-i','pipe:0','-map_metadata','-1','-c:a','flac',
                        str(recording/f'desk-{hand}.flac')],input=data.tobytes(),check=True)
    print(f'{len(events)} score events • {info["duration"]:.3f} s • mono {RATE} Hz • {out}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
    render(parser.parse_args().out)
