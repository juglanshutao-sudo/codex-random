"""A two-tone bench study, independent of the score and final synthesizer."""
import csv
from pathlib import Path
import wave
import numpy as np

HERE = Path(__file__).resolve().parent
RATE = 12000
for name, before, after in [('outbound', .75, .5), ('homebound', .5, .75)]:
    mix = np.zeros((RATE*6, 2), dtype='<i2')
    for channel, step, start, stop in [(0, before, 0, 3), (1, after, 0, 6)]:
        for hit in np.arange(start, stop, step):
            t = np.arange(240) / RATE
            voice = np.cos(2*np.pi*(360+channel*540)*t)*np.exp(-t*160)
            i = round(hit*RATE)
            mix[i:i+len(t), channel] = (voice*19500).astype('<i2')
    path = HERE / (name + '.wav')
    with wave.open(str(path), 'wb') as f:
        f.setparams((2, 2, RATE, 0, 'NONE', 'raw'))
        f.writeframes(mix.tobytes())
    with wave.open(str(path)) as f:
        decoded = np.frombuffer(f.readframes(f.getnframes()), dtype='<i2').reshape(-1, 2)
    with (HERE/(name+'.csv')).open('w') as file:
        writer = csv.writer(file)
        writer.writerow(['lane', 'onset_frame', 'elapsed_interval_ms'])
        for channel, expected in [(0,before), (1,after)]:
            indexes = np.flatnonzero(decoded[:,channel] > 19000)
            assert (np.diff(indexes) == expected*RATE).all()
            writer.writerows((channel, i, '' if n==0 else (i-indexes[n-1])*1000/RATE) for n,i in enumerate(indexes))
