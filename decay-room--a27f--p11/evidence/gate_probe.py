"""Same deterministic signal with and without a late attenuation of the recording."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from decay import analyze
from examples import response


def gated_signal(seed=11, noise=.014, rate=8000):
    signal = list(response(seed=seed, noise=noise, rate=rate))
    # A recorder ramps the last 15% down by 40 dB over 60 ms.
    return [x * 10**(-2 * min(1., max(0., (i/rate-1.02)/.06)))
            for i, x in enumerate(signal)]


if __name__ == '__main__':
    for name, signal in [('ordinary', list(response(noise=.014))), ('fade', gated_signal())]:
        result, _ = analyze(signal, 8000)
        print(name, 'T20', result['fits']['T20']['seconds'],
              'reasons', result['fits']['T20']['reasons'],
              'T30', result['fits']['T30']['seconds'])
