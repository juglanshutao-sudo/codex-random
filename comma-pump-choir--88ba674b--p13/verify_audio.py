"""Read delivered PCM only: blind single-voice FFT pitch estimates, independent of compiler/TSV."""
from pathlib import Path
import argparse
import wave
import numpy as np

# Mid-chord windows in seconds, read from the five-chord rehearsal protocol at 96 BPM.
STARTS = (0.3, 1.55, 2.8, 4.05, 5.3)
# Frequencies independently derived from the handover equations in evidence/v0.py.
ROOTS = np.array([132, 110, 440/3, 880/9, 3520/27])
WEIGHTS = np.array([[1,1.5,2,2.5], [1,2,2.4,3], [1,1.5,2,2.4], [1,2.5,3,4], [1,2,2.5,3]])


def decode(file):
    with wave.open(str(file), 'rb') as handle:
        rate = handle.getframerate()
        assert handle.getsampwidth() == 2 and handle.getcomptype() == 'NONE'
        data = np.frombuffer(handle.readframes(handle.getnframes()), dtype='<i2')
        data = data.reshape(-1, handle.getnchannels()).astype(float) / 32768
    return rate, data


def estimate(data, rate):
    # Formants can boost the octave. Pick the lowest prominent local peak without a pitch hint.
    nfft = 8 * len(data)
    mag = np.abs(np.fft.rfft(data * np.hanning(len(data)), n=nfft))
    lo, hi = round(35*nfft/rate), round(3000*nfft/rate)
    peaks = np.flatnonzero((mag[1:-1] > mag[:-2]) & (mag[1:-1] >= mag[2:])) + 1
    prominent = peaks[(peaks >= lo) & (peaks < hi) & (mag[peaks] > 0.25 * mag[lo:hi].max())]
    k = prominent[0]
    a, b, c = np.log(mag[k-1:k+2])
    return (k + 0.5*(a-c)/(a-2*b+c)) * rate / nfft


def verify(directory, repaired):
    roots = ROOTS.copy()
    if repaired:
        roots[2:] *= 81/80
    target = roots[:, None] * WEIGHTS
    measured = np.empty_like(target)
    for j, voice in enumerate('BTAS'):
        rate, arr = decode(directory / f'{voice}.wav')
        assert arr.shape == (round(rate*6.875), 1)
        for i, start in enumerate(STARTS):
            a, b = round(start*rate), round((start+.65)*rate)
            measured[i,j] = estimate(arr[a:b,0], rate)
    for i, name in enumerate(('I','vi','ii','V','end')):
        print(f'{name:4}', ' '.join(f'{freq:9.4f}' for freq in measured[i]), ' Hz  [B T A S]')
    errors = np.abs(1200*np.log2(measured/target))
    print(f'max error vs hand-calculated pitch {errors.max():.5f} cents')
    print(f'bass end/start {1200*np.log2(measured[-1,0]/measured[0,0]):+.5f} cents')
    print(f'tenor ii/vi {1200*np.log2(measured[2,1]/measured[1,1]):+.5f} cents')
    assert errors.max() < 0.1
    rate, mix = decode(directory / 'mix.wav')
    assert mix.shape == (round(rate*6.875), 2)
    rms, peak = np.sqrt(np.mean(mix**2)), np.max(np.abs(mix))
    assert 0.01 < rms < 0.8 and peak < .9999
    print(f'stereo mix {rate} Hz, {len(mix)} frames, RMS {rms:.5f}, peak {peak:.5f}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--repaired', action='store_true')
    args = p.parse_args()
    verify(args.directory, args.repaired)
