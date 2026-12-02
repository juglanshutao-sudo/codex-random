"""Bound the difference between an authored F0 component and a range of harmonics."""
import json
import numpy as np

fs = 24000
f0 = 120
t = np.arange(fs) / fs
def band(partials):
    return sum(np.sin(2*np.pi*f0*n*t + 0.13*n) / n for n in partials)
def readout(signal):
    scale = np.abs(np.fft.rfft(np.hanning(len(t))*signal))
    period = fs // f0
    return {'f0_relative_db': round(float(20*np.log10(max(scale[f0]/max(scale), 1e-15))),2),
            'period_correlation': round(float(np.corrcoef(signal[period:], signal[:-period])[0,1]),6),
            'peak': round(float(abs(signal).max()),6)}
both = band([2,3,4,5,6,7])
wrong = both + band([1])*.2
print(json.dumps({name: readout(x) for name,x in [('upper_pair',both),('added_fundamental_control',wrong),('even_voice',band([2,4,6])),('odd_voice',band([3,5,7]))]}, indent=2))
