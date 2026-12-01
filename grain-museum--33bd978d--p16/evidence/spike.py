"""Two hypotheses checked before rendering the piece. Run from project root."""
import numpy as np
from scipy.io import wavfile

rate, paper = wavfile.read("corpus/paper.wav")
paper = paper / 32768
grain, hop = 960, 240
blocks = np.lib.stride_tricks.sliding_window_view(paper, grain)[::hop]
window = np.hanning(grain + 2)[1:-1]
power = np.abs(np.fft.rfft(blocks * window)) ** 2
spectra = np.sqrt(power / (power.sum(1, keepdims=True) + 1e-14))
donors = [3, 10, 18, 31, 50, 64, 80]
queries = spectra[donors]
nearest = ((queries[:, None] - spectra) ** 2).sum(-1).argmin(1)
length = (len(blocks) - 1) * hop + grain
output, weight = np.zeros(length), np.zeros(length)
for offset, block in enumerate(blocks):
    sl = slice(offset * hop, offset * hop + grain)
    output[sl] += block * window
    weight[sl] += window
error = np.max(np.abs(output / weight - paper[:length]))
print(f"archived paper at {rate} Hz, {len(blocks)} grains")
print("known grain addresses:", donors)
print("matched grain addresses:", nearest.tolist())
print("reconstruction maximum absolute sample error:", error)
assert nearest.tolist() == donors and error < 1e-10
