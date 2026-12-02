"""Compare two pickup positions on the same excitation after the initial strike."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from comb_score import RATE, Voice, pluck

ratios = []
for point in (.25, .5):
    x = pluck(57, Voice(.13, .08, 2, 0, 1, point), 1, 17)
    part = x[round(.05*RATE):round(.25*RATE)]
    hz = np.fft.rfftfreq(len(part), 1/RATE)
    magnitude = abs(np.fft.rfft(part*np.hanning(len(part))))
    fundamental = max(magnitude[abs(hz-220)<12])
    second = max(magnitude[abs(hz-440)<12])
    ratio = 20*np.log10(second/fundamental)
    print(f"A3 pickup {point:.2f} harmonic2/fundamental {ratio:.2f} dB")
    ratios.append(ratio)
assert ratios[0]-ratios[1] > 35
