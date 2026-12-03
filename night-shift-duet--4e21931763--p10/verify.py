"""Measure the delivered waveform and compare the compressed listening copies."""
import argparse
import csv
import hashlib
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

def require(condition, message):
    if not condition:
        raise ValueError(message)

def decode(path):
    meta = subprocess.run(['ffprobe','-v','error','-select_streams','a:0','-show_entries',
                           'stream=channels,sample_rate','-of','json',str(path)],capture_output=True,check=True)
    stream = json.loads(meta.stdout)['streams'][0]
    require((stream['channels'],int(stream['sample_rate'])) == (1,24000),f'{path.name}: channel/rate')
    raw = subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','f64le','-codec:a','pcm_f64le','-'],
                         stdout=subprocess.PIPE,check=True)
    return np.frombuffer(raw.stdout,'<f8')

def db(x):
    return round(float(20*np.log10(max(x, 1e-12))),3)

def measure(root):
    directory = root/'recording'
    info = json.loads((root/'score/timeline.json').read_text())
    with (root/'score/events.csv').open() as f:
        rows = list(csv.DictReader(f))
    with wave.open(str(directory/'night-shift.wav'),'rb') as w:
        rate = w.getframerate()
        require((w.getnchannels(),rate,w.getsampwidth()) == (1,24000,2),'master format')
        pcm = w.readframes(w.getnframes())
        y = np.frombuffer(pcm,'<i2') / 32768
    require(len(y) == round(info['duration']*rate),'duration')
    require(.5 < np.max(abs(y)) < .95,'master peak')
    require(np.max(abs(y[-rate//4:])) == 0,'tail clearance')
    # Find the attacks across the whole file before consulting the score. Peaks
    # of positive differences in short, high-frequency energy identify key edges.
    hop = 48
    edge = np.diff(y, prepend=0)
    blocks = edge[:len(y)//hop*hop].reshape(-1,hop)
    power = np.sqrt(np.mean(blocks**2,axis=1))
    novelty = power - np.r_[np.zeros(3),power[:-3]]
    indices, _ = find_peaks(novelty, height=.019, prominence=.015, distance=29)
    attack_times = indices*hop/rate
    keys = [r for r in rows if r['action']=='key']
    targets = sorted(set(float(r['second']) for r in keys))
    distances = [min(abs(attack_times-t)) for t in targets]
    hit = sum(d <= .012 for d in distances)
    require(hit >= .96*len(targets),'attack coverage')
    spectra = []
    bands = []
    for row in keys:
        t = float(row['second'])
        start, end = round((t+.013)*rate), round((t+.081)*rate)
        seg = y[start:end] * np.hanning(end-start)
        mag = np.abs(np.fft.rfft(seg, 16384))
        low, high = int(70*16384/rate), int(1450*16384/rate)
        freq = (np.argmax(mag[low:high])+low)*rate/16384
        note = 69 + 12*np.log2(freq/440)
        spectra.append(abs(note-int(row['midi'])))
        bands.append((int(row['act']),int(row['bar']),row['hand'],t,note))
    require(np.quantile(spectra,.95)<.35,'pitched keys')
    windows = {}
    for label, act, lo, hi in [('first',1,3,4),('exchange',2,3,7),('signature',3,6,7)]:
        in_window = [r for r in bands if r[0]==act and lo<=r[1]<=hi]
        medians = [np.median([r[4] for r in in_window if r[2]==h]) for h in ('A','B')]
        onset_matches = sorted(set(attack_times[np.argmin(abs(attack_times-r[3]))] for r in in_window))
        windows[label] = dict(median_register_gap_semitones=round(float(abs(medians[1]-medians[0])),2),
                              median_attack_interval_ms=round(1000*float(np.median(np.diff(onset_matches))),2))
    require(windows['exchange']['median_register_gap_semitones'] > 16 and
            windows['first']['median_register_gap_semitones'] < 5 and
            windows['signature']['median_register_gap_semitones'] < 1,'three-act register arc')
    require(windows['exchange']['median_attack_interval_ms'] < windows['first']['median_attack_interval_ms']
            < windows['signature']['median_attack_interval_ms'],'three-act pulse arc')
    focus = slice(*(round(info['focus'][k]*rate) for k in ('start','end')))
    cuts = {'night-shift':y, 'focus-mix':y[focus]}
    for act in info['acts']:
        cuts[f"act-{act['act']}"] = y[round(act['start']*rate):round(act['end']*rate)]
    similarities = {}
    for name, target in cuts.items():
        got = decode(directory/f'{name}.mp3')
        require(got.size == target.size, f'{name}: gapless sample count')
        similarities[name] = round(float(np.corrcoef(got,target)[0,1]),6)
        require(similarities[name] > .99,f'{name}: decoded waveform')
    a,b = [decode(directory/f'focus-{h}.mp3') for h in ('A','B')]
    require(len(a)==len(b)==len(y[focus]),'focus stem lengths')
    residual = np.linalg.norm(a+b-decode(directory/'focus-mix.mp3')) / np.linalg.norm(y[focus])
    require(residual < .09,'focus reconstruction')
    require(abs(np.corrcoef(a,b)[0,1])<.35,'focus stems duplicated')
    return dict(master_sha256=hashlib.sha256((directory/'night-shift.wav').read_bytes()).hexdigest(),
                master_bytes=(directory/'night-shift.wav').stat().st_size,
                compressed_bytes=(directory/'night-shift.mp3').stat().st_size,
                seconds=len(y)/rate,rate_hz=rate,channels=1,peak_dbfs=db(np.max(abs(y))),
                rms_dbfs=db(np.sqrt(np.mean(y*y))),event_rows=len(rows),key_rows=len(keys),
                scored_unique_key_onsets=len(targets),independently_detected_peaks=len(indices),
                score_onsets_matched_within_12ms=int(hit),
                median_absolute_onset_error_ms=round(float(np.median(distances))*1000,3),
                p95_absolute_pitch_error_semitones=round(float(np.quantile(spectra,.95)),3),
                measurement_windows=windows,decoded_mp3_correlations=similarities,
                focus_stems_reconstruction_error_db=db(residual))
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent)
    try:
        print(json.dumps(measure(p.parse_args().root),indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError, wave.Error) as exc:
        p.exit(1,f'Audio verification failed: {exc}\n')
