"""Decode every entire demo, measure it, and extract the five entry windows for listening."""
import io
import json
from pathlib import Path
import subprocess
import sys
import wave
import numpy as np

root = Path(__file__).resolve().parents[1]
rate = 22050
rows = []
windows = []
for part, entry, hz in [('square',1,196),('treble',7,392),('alto',8,293.665),
                        ('tenor',5,196),('bass',6,98)]:
    file = root/'demo'/f'{part}.mp3'
    raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-f','s16le',
                                   '-ar',str(rate),'-ac','2','-'])
    sig = np.frombuffer(raw,'<i2').reshape(-1,2)/32768
    seconds = len(sig)/rate
    cue = 0 if part == 'square' else 2.5
    assert abs(seconds - (40+cue)) < .001
    at = (entry-1)*2.5 + cue
    mono = sig.mean(axis=1)
    clip = mono[round((at+.080)*rate):round((at+.36)*rate)]
    window = np.hanning(len(clip))*clip
    bins = np.abs(np.fft.rfft(window, n=65536))
    freq = np.fft.rfftfreq(65536,1/rate)
    near = (freq >= .96*hz) & (freq <= 1.04*hz)
    observed = freq[near][np.argmax(bins[near])]
    assert abs(observed/hz-1) < .006
    rows.append(dict(file=file.name,samples_per_channel=len(sig),seconds=seconds,
                     peak=round(float(abs(sig).max()),4),rms=round(float(np.mean(sig**2)**.5),4),
                     test_entry_seconds=at,expected_fundamental_hz=hz,
                     measured_peak_hz=round(float(observed),3)))
    lo = 15 if part == 'square' else at-.65
    hi = lo + (5 if part == 'square' else 3.25)
    windows.extend([mono[round(lo*rate):round(hi*rate)],np.zeros(rate//4)])
print(json.dumps(rows,indent=2))
if len(sys.argv) > 1:
    combined = np.concatenate(windows)
    with wave.open(sys.argv[1],'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE','not compressed'))
        wav.writeframes(np.round(combined*32767).astype('<i2').tobytes())
