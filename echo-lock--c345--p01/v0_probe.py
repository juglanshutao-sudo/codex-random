"""Small standalone signed-lag sanity check retained from V0."""
import numpy as np


def probe():
    rng = np.random.default_rng(121)
    source = rng.standard_normal(160)
    source[:15] = 0
    source[-15:] = 0
    for delay in [-9, 0, 9]:
        observed = np.roll(source, delay)
        raw = np.correlate(observed, source, "full")
        raw_lag = int(np.argmax(raw)) - len(source) + 1
        cross = np.fft.rfft(observed, 512) * np.fft.rfft(source, 512).conjugate()
        scores = np.fft.irfft(cross / np.maximum(abs(cross), 1e-12), 512)
        lags = np.arange(-20, 21)
        measured = int(lags[np.argmax(scores[lags])])
        print(f"true={delay:+} raw={raw_lag:+} phat={measured:+}")
        assert delay == raw_lag == measured


if __name__ == "__main__":
    probe()
