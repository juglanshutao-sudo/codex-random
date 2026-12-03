"""Full-frequency periodic STFT error experiment. Run with --help."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import tempfile

import numpy as np


def read_design(data):
    fields = {"samples", "length", "hops", "hann_floors", "trials", "seed"}
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("expected fields " + ", ".join(sorted(fields)))
    n, length, trials, seed = (data[k] for k in ("samples", "length", "trials", "seed"))
    if not all(type(x) is int for x in (n, length, trials, seed)):
        raise ValueError("samples, length, trials and seed must be integers")
    if not 2 <= length <= n or trials < 2 or seed < 0:
        raise ValueError("require 2 <= length <= samples, trials >= 2 and seed >= 0")
    hops, floors = data["hops"], data["hann_floors"]
    if (not isinstance(hops, list) or not hops or
            any(type(h) is not int or h <= 0 or n % h for h in hops)):
        raise ValueError("each positive hop must divide samples exactly")
    if (not isinstance(floors, list) or
            any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1 for v in floors)):
        raise ValueError("hann_floors must be a list of finite Hann offsets from 0 to 1")
    if len(set(hops)) != len(hops) or len(set(floors)) != len(floors):
        raise ValueError("repeat hop or Hann floor in design")
    return data


def window(length, floor):
    samples = np.arange(length)
    w = np.ones(length) if floor is None else floor + np.sin(np.pi * samples / length)**2
    return w * (math.sqrt(length) / np.linalg.norm(w))


class PeriodicSTFT:
    def __init__(self, n, w, hop):
        self.n = n
        self.w = w
        self.hop = hop
        self.indices = (np.arange(0, n, hop)[:, None] + np.arange(len(w))) % n
        phase = np.arange(len(w)) % hop
        profile = np.bincount(phase, weights=w**2, minlength=hop)
        positive = np.bincount(phase[w != 0], minlength=hop) > 0
        if np.any(positive & (profile == 0)):
            raise ValueError("numerical range: positive phase energy underflows binary64; "
                             "this is not a zero-coverage certificate")
        if np.any(positive & (profile <= 1 / sys.float_info.max)):
            raise ValueError("numerical range: inverse squared gain exceeds the binary64 "
                             "energy range for a covered phase")
        self.d = np.tile(profile, n // hop)

    def analysis(self, signal):
        return np.fft.fft(signal[self.indices] * self.w, norm="ortho")

    def inverse(self, coeff):
        """Canonical synthesis; leading dimensions form a batch."""
        if np.min(self.d) <= 0:
            raise ValueError("zero coverage; exact reconstruction is impossible")
        frames = np.fft.ifft(coeff, norm="ortho") * self.w
        out = np.zeros((*frames.shape[:-2], self.n), dtype=complex)
        for index, place in enumerate(self.indices):
            out[..., place] += frames[..., index, :]
        return out / self.d


def measured_energies(stft, seed, trials):
    rng = np.random.default_rng(np.random.SeedSequence([seed, stft.n, len(stft.w), stft.hop]))
    shape = stft.indices.shape
    size = math.prod(shape)
    # Keep batch memory roughly constant for long transforms.
    batch = max(1, min(32, 262144 // size))
    energies = []
    for start in range(0, trials, batch):
        count = min(trials-start, batch)
        pair = rng.standard_normal((count, *shape, 2))
        z = pair[..., 0] + 1j * pair[..., 1]
        z /= np.linalg.norm(z, axis=(1, 2), keepdims=True)
        y = stft.inverse(z)
        energies.extend(np.sum(abs(y)**2, axis=1).tolist())
    return np.array(energies)


def run_case(design, hop, floor):
    n, length = design["samples"], design["length"]
    frame = PeriodicSTFT(n, window(length, floor), hop)
    k = frame.indices.size
    d = frame.d
    j = int(d.argmin())
    impulse = np.zeros(n)
    impulse[j] = 1
    coeff = frame.analysis(impulse)
    row = {"window": "rect" if floor is None else "hann", "floor": floor, "hop": hop,
           "coefficients": k, "phase_energy": d[:hop].tolist(), "weakest_sample": j,
           "d_min": float(d[j]), "d_max": float(max(d)), "d_mean": float(d.mean())}
    if d[j] == 0:
        loss = float(np.linalg.norm(coeff))
        row.update(status="singular", null_input_norm=1.0, null_coeff_norm=loss, passed=loss == 0)
        return row
    inverse_energy = 1/d
    scale = float(inverse_energy.max())
    mean_inverse = float((inverse_energy / scale).mean()) * scale
    prediction = mean_inverse * (n / k)
    worst = 1 / math.sqrt(d[j])
    actual = float(np.linalg.norm(frame.inverse(coeff / np.linalg.norm(coeff))))
    energies = measured_energies(frame, design["seed"], design["trials"])
    scale = float(energies.max())
    normalized = energies / scale if scale else energies
    observed = float(normalized.mean()) * scale
    se = float(normalized.std(ddof=1) / math.sqrt(len(energies))) * scale
    # All samples have nonzero amplitude. Weak phases are exercised in every case.
    t = np.arange(n)
    clean = np.exp(2j*np.pi*(t/n)**2) + 0.3*np.cos(2*np.pi*t*5/n)
    clean_rel = float(np.linalg.norm(frame.inverse(frame.analysis(clean))-clean) / np.linalg.norm(clean))
    row.update(
        status="invertible", white_predicted_rms=math.sqrt(prediction),
        white_observed_rms=math.sqrt(observed), white_squared_se=se,
        white_squared_ci95=[observed-1.96*se, observed+1.96*se],
        worst_predicted=worst, worst_observed=actual,
        tight_white_rms=math.sqrt(n/(k*d.mean())), tight_worst=1/math.sqrt(d.mean()),
        per_coefficient_sigma_rms=math.sqrt(mean_inverse),
        clean_relative_error=clean_rel, white_squared_trials=energies.tolist(),
        passed=bool(abs(observed-prediction) <= 5*se + 1e-13*prediction
                    and abs(actual/worst-1) <= 1e-9 and clean_rel <= 1e-10))
    return row


def run(design):
    read_design(design)
    rows = [run_case(design, h, f) for h in design["hops"]
            for f in [None, *design["hann_floors"]]]
    return {"schema": 1, "design": design, "cases": rows, "passed": all(r["passed"] for r in rows)}


def save(result, path):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf8") as fp:
        temp = Path(fp.name)
    try:
        temp.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf8")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path, help="JSON experiment design, e.g. examples/registered.json")
    parser.add_argument("--output", type=Path, required=True, help="machine result, including every trial")
    args = parser.parse_args()
    try:
        if args.design.resolve() == args.output.resolve():
            raise ValueError("choose an output distinct from the input design")
        result = run(json.loads(args.design.read_text(encoding="utf8")))
        save(result, args.output)
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"frame_noise: {exc}\n")
    print("window        floor  hop   sphere RMS (pred/meas)     worst (pred/meas)      check")
    for r in result["cases"]:
        prefix = f"{r['window']:8s} {str(r['floor']):>9s} {r['hop']:4d}"
        if r["status"] == "singular":
            print(prefix, f" null input at sample {r['weakest_sample']}, coefficient norm {r['null_coeff_norm']:.3g}")
        else:
            print(prefix, f"  {r['white_predicted_rms']:8.4f}/{r['white_observed_rms']:<8.4f}",
                  f"  {r['worst_predicted']:8.4f}/{r['worst_observed']:<8.4f}",
                  "   pass" if r["passed"] else "   FAIL")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
