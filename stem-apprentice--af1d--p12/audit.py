"""Check the decoded demo PCM, emit listening reel and source-specific measurements."""
import argparse
import json
from pathlib import Path
import numpy as np

from separator import read_wav, write_pcm


def rms(signal):
    return np.sqrt(np.mean(signal * signal))


def audit(session, output):
    folder = Path(session) / "kit"
    rate, mix = read_wav(folder / "mix.wav")
    stems = {}
    checks = {}
    for label in ("kick", "snare", "hat"):
        sr, x = read_wav(folder / "stems" / f"{label}.wav")
        _, ref = read_wav(folder / "truth" / f"{label}.wav")
        if sr != rate or x.shape != mix.shape or ref.shape != mix.shape:
            raise ValueError(f"Misaligned {label} WAV")
        stems[label] = x
        # Compare 10 ms frames where the reference is at least 45 dB below its peak
        # frame RMS and the mixed kit is active. Uses decoded audio, including quantization.
        win = rate // 100
        ref_levels = np.sqrt(np.mean(ref.reshape(-1, win) ** 2, axis=1))
        mix_levels = np.sqrt(np.mean(mix.reshape(-1, win) ** 2, axis=1))
        quiet = (ref_levels < ref_levels.max() * 10 ** (-45 / 20)) & (mix_levels > .015)
        bleed = rms(x.reshape(-1, win)[quiet]) / rms(mix.reshape(-1, win)[quiet])
        peak = np.abs(x).max()
        checks[label] = dict(peak_dbfs=round(20 * np.log10(peak), 2),
                             rms_dbfs=round(20 * np.log10(rms(x)), 2),
                             clipped_samples=int(np.count_nonzero((x >= 32767 / 32768) | (x <= -1))),
                             off_source_active_frames=int(quiet.sum()),
                             off_source_bleed_vs_mix_db=round(20 * np.log10(max(bleed, 1e-12)), 2))
    total_error = mix - sum(stems.values())
    checks["remix_peak_error"] = float(np.abs(total_error).max())
    # Two seconds per panel, 250 ms between panels. All clips retain the original gain.
    panels = [mix, stems["kick"], stems["snare"], stems["hat"], stems["kick"] + stems["snare"]]
    gap = np.zeros((rate // 4, 1))
    reel = []
    for panel in panels:
        if reel:
            reel.append(gap)
        reel.append(panel[:2 * rate])
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    write_pcm(output / "audition.wav", rate, np.concatenate(reel))
    (output / "quality.json").write_text(json.dumps(checks, indent=2) + "\n")
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session")
    parser.add_argument("output")
    args = parser.parse_args()
    print(json.dumps(audit(args.session, args.output), indent=2))
