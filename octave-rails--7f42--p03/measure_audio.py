"""Independent waveform check of the 3 x 8 s demo. Requires NumPy and SciPy."""
import argparse
import csv
import sys

import numpy as np
from scipy.io import wavfile
from scipy.optimize import minimize_scalar
from scipy.signal import hilbert


def estimate(samples, rate):
    # Ignore fades and Hilbert edge artifacts. Average squared analytic amplitude to 100 Hz.
    envelope = abs(hilbert(samples.astype(float)))**2
    block = rate//100
    x = envelope[rate//4:-rate//4].reshape(-1, block).mean(axis=1)
    t = np.arange(len(x))*block/rate
    level = x.mean()
    x -= level
    tss = np.dot(x, x)
    if not np.isfinite(tss) or level <= 0 or tss <= len(x) * (1.e-6 * level)**2:
        return None

    def residual(hz):
        phase = 2*np.pi*hz*t
        basis = np.column_stack((np.ones(len(x)), np.cos(phase), np.sin(phase)))
        coeff = np.linalg.lstsq(basis, x, rcond=None)[0]
        err = x - basis@coeff
        return np.dot(err, err)/tss

    # Scan the entire reportable band first because the one-tone fit has local minima.
    grid = np.arange(.025, 40.01, .05)
    best = min(grid, key=residual)
    fit = minimize_scalar(residual, bounds=(max(.01, best-.05), best+.05), method="bounded")
    return fit.x, 1-fit.fun


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wav")
    parser.add_argument("pair_csv")
    parser.add_argument("--pair", default=4, type=int)
    args = parser.parse_args()
    rate, x = wavfile.read(args.wav)
    if x.ndim != 1 or rate not in (16000, 32000, 48000) or len(x) != 25*rate:
        parser.error("expected the mono 3 x 8 s Octave Rails demo with two half-second gaps")
    with open(args.pair_csv, newline="", encoding="utf-8") as handle:
        targets = {r["method"]: float(r["beat_hz"]) for r in csv.DictReader(handle)
                   if int(r["k"]) == args.pair}
    ok = True
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["method", "target_hz", "measured_hz", "error_hz", "fit_r2", "status"])
    for i, name in enumerate(("tet", "first", "multi")):
        start = i*int(8.5*rate)
        measurement = estimate(x[start:start+8*rate], rate)
        target = targets[name]
        if measurement is None:
            writer.writerow([name, f"{target:.6f}", "", "", "", "no measurable modulation"])
            ok = False
            continue
        hz, fit_r2 = measurement
        if not .05 <= target <= 40:
            status = "outside validated band"
        else:
            status = "pass" if abs(target-hz) < .125 and fit_r2 >= .99 else "fail"
        ok &= status == "pass"
        writer.writerow([name, f"{target:.6f}", f"{hz:.6f}", f"{abs(target-hz):.6f}",
                         f"{fit_r2:.6f}", status])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
