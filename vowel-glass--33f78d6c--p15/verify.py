"""Re-render the actual work and test its controls and audible spectrum."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

import numpy as np
from scipy.signal import periodogram

from vowel_glass import PALETTE, RATE, interpolate, read_score

HERE = Path(__file__).resolve().parent


def run(score, out, success=True):
    p = subprocess.run([sys.executable, HERE / "vowel_glass.py", score, out],
                       capture_output=True, text=True)
    assert (p.returncode == 0) == success, (score, p.stderr)
    return p.stderr


def read_pcm(folder):
    with wave.open(str(folder / "voice.wav")) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, RATE)
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    original = HERE / "examples/after-the-kiln.vgs"
    score = read_score(original)
    metrics = {}
    with TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        full = tmp / "full"
        run(original, full)
        for name in ("voice.wav", "trace.csv"):
            assert digest(full/name) == digest(HERE/"performance"/name)
        metrics["bundled_wav_sha256"] = digest(full/"voice.wav")
        metrics["bundled_trace_sha256"] = digest(full/"trace.csv")
        pcm = read_pcm(full)
        assert len(pcm) == round(score.times[-1]*RATE) and pcm[0] == pcm[-1] == 0
        metrics["frames"] = len(pcm)
        metrics["sample_peak_dbfs"] = round(20*np.log10(np.abs(pcm).max()/32768), 3)
        metrics["rms_dbfs"] = round(10*np.log10(np.mean((pcm/32768)**2)), 3)
        assert -12 < metrics["sample_peak_dbfs"] < -0.5
        assert -25 < metrics["rms_dbfs"] < -7
        trace = list(csv.DictReader((full/"trace.csv").read_text().splitlines()))
        assert len(trace) >= 897 and float(trace[-1]["seconds"]) == 8.96
        hz = np.array([float(p["f2_hz"]) for p in trace])
        assert hz.min() == 700 and hz.max() == 2270
        cols = interpolate(score, score.times)
        assert np.allclose(cols, score.controls, atol=1e-9)
        inner = score.times[1:-1]
        dt = .00001
        sides = interpolate(score, inner+dt) - interpolate(score, inner-dt)
        metrics["largest_f2_span_across_knot_20us_hz"] = round(np.abs(sides[:,5]).max(),8)
        assert np.abs(sides[:,5]).max() < .0001
        edited = tmp/"edited.vgs"
        edited.write_text(original.read_text().replace("0.88   o", "0.88   i"))
        run(edited, tmp/"edit")
        assert digest(tmp/"edit/voice.wav") != digest(full/"voice.wav")
        assert digest(tmp/"edit/trace.csv") != digest(full/"trace.csv")
        metrics["edited_wav_sha256"] = digest(tmp/"edit/voice.wav")
        assert "exists" in run(edited, full, False)
        assert digest(full/"voice.wav") == metrics["bundled_wav_sha256"]
        for invalid in ("nan", "inf", "9999", "-30", "word"):
            edited.write_text(original.read_text().replace("146.83", invalid))
            assert ":5:" in run(edited, tmp/"invalid", False)
            assert not (tmp/"invalid").exists()
        contrast = {}
        for name in ("frost","three-taps"):
            path = HERE/f"examples/{name}.vgs"
            out = tmp/name
            run(path, out)
            changed = tmp/(name+".vgs")
            source = path.read_text().splitlines()
            changed.write_text("\n".join("seed 997" if line.startswith("seed ") else line for line in source))
            run(changed, tmp/(name+"-newseed"))
            samples = read_pcm(out)
            counted = int(np.count_nonzero(samples != read_pcm(tmp/(name+"-newseed"))))
            assert (counted > 0) == (name == "frost")
            contrast[name] = {"frames": len(samples), "changed_samples_with_new_seed": counted}
        metrics["contrasts"] = contrast
        spectra = {}
        for vowel in ("a", "i", "u"):
            held = tmp/f"held-{vowel}.vgs"
            held.write_text(f"title hold\nseed 2\n0 {vowel} 100 .85 1 0\n1 {vowel} 100 .85 1 0")
            out = tmp/f"held-{vowel}"
            run(held, out)
            samples = read_pcm(out)[3000:-3000].astype(float)
            freq, power = periodogram(samples, fs=RATE, window="hann")
            observed = []
            for center in PALETTE[vowel]:
                band = np.abs(freq-center)<190
                peak = float(freq[band][np.argmax(power[band])])
                assert abs(center-peak) <= 55
                observed.append(round(peak,1))
            spectra[vowel] = {"target_hz": PALETTE[vowel], "observed_harmonics_hz": observed}
        metrics["measured_spectra"] = spectra
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
