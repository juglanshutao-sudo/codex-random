"""Known-frequency scoring and matched strong-only controls for paired tones."""
from dataclasses import dataclass

import numpy as np
from scipy.signal import find_peaks


@dataclass(frozen=True)
class Peaks:
    first: float
    second: float
    first_db: float
    second_db: float
    dip_db: float

    def passes(self, level, threshold):
        return bool(abs(self.first_db) <= 3 and abs(self.second_db-level) <= 3
                    and self.dip_db >= threshold)


def read_peaks(spec, pad, first, second):
    """Read two distinct local maxima closest to their known generating bins."""
    peaks = find_peaks(spec)[0]
    picks = []
    for freq in (first, second):
        eligible = peaks[np.abs(peaks / pad - freq) <= 0.5]
        if not eligible.size:
            return None
        picks.append(int(eligible[np.argmin(abs(eligible / pad - freq))]))
    a, b = picks
    if a >= b:
        return None
    peak_a, peak_b = spec[a], spec[b]
    valley = max(spec[a:b+1].min(), 1e-300)
    return Peaks(a/pad, b/pad, 20*np.log10(peak_a), 20*np.log10(peak_b),
                 20*np.log10(min(peak_a, peak_b)/valley))


def passes(reading, level, threshold):
    return reading is not None and reading.passes(level, threshold)
