"""Optional NumPy/SciPy cross-check, independent PCM reader and regression."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.stats import linregress


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wav', type=Path)
    parser.add_argument('--channel', type=int, default=1)
    args = parser.parse_args()
    result = json.loads(subprocess.check_output(
        [sys.executable, str(Path(__file__).with_name('decay.py')), str(args.wav),
         '--channel',str(args.channel)], text=True))
    rate, signal = wavfile.read(args.wav)
    channel = signal if signal.ndim == 1 else signal[:,args.channel-1]
    values = channel.astype(np.float64)
    if channel.dtype == 'uint8':
        values -= 128
    energy = np.cumsum((values[::-1]**2))[::-1]
    with np.errstate(divide='ignore', invalid='ignore'):
        level = 10*np.log10(energy/energy[0])
    for name, high, low in [('EDT',0,-10),('T20',-5,-25),('T30',-5,-35)]:
        positions = np.flatnonzero((level <= high) & (level >= low))
        fit = result['fits'][name]
        if fit['seconds'] is None:
            print(name, 'project rejected', ','.join(fit['reasons']))
            continue
        slope = linregress(positions/rate,level[positions]).slope
        expected = -60/slope
        error = abs(expected-fit['seconds'])
        print(f'{name:<4} scipy={expected:.9f} project={fit["seconds"]:.9f} '
              f'absolute_difference_s={error:.3g}')
        if error > 1e-6:
            raise SystemExit('accepted fit differs from independent regression')


if __name__ == '__main__':
    main()
