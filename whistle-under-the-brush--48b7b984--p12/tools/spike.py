"""V0: a deletion test with a deliberately contaminated counterexample."""
import json
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt

out = Path(__file__).resolve().parents[1] / "evidence/v0"
fs = 32000
t = np.arange(fs * 3 // 2) / fs
phase = 2 * np.pi * np.cumsum(660 + 180 * t) / fs
tone = np.rint(3250 * np.sin(phase) * np.minimum(1, np.minimum(t, 1.5 - t) / .04)).astype(int)
brush = sosfilt(butter(4, [.03, .09], btype="bandpass", output="sos"),
                np.random.default_rng(1223).normal(size=t.size))
brush = np.rint(5500 * brush * np.clip(np.minimum(t - .50, .84 - t) / .03, 0, 1)).astype(int)
a, b = round(.58 * fs), round(.76 * fs)
cut = tone.copy()
cut[a:b] = 0
mix = cut + brush
fake = cut.copy()
fake[a:b] = np.rint(33 * np.sin(phase[a:b]))
for name, pcm in [('continuous', tone), ('cut', cut), ('brush', brush), ('mix', mix)]:
    with wave.open(str(out / (name + '.wav')), 'wb') as w:
        w.setparams((1, 2, fs, 0, 'NONE', 'not compressed'))
        w.writeframes(pcm.astype('<i2').tobytes())
print(json.dumps(dict(samples=[a,b], gap_nonzero=int(np.count_nonzero(cut[a:b])),
                      mix_brush_mismatches=int(np.count_nonzero((mix-brush)[a:b])),
                      original_rms_dbfs=float(20*np.log10(np.sqrt(np.mean(tone[a:b]**2))/32768)),
                      leak_detected=bool(np.any(fake[a:b])), fake_peak_lsb=int(abs(fake[a:b]).max())),
                 indent=2))
