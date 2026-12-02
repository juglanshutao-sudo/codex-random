"""Held-out loop robustness curve with a time-invariant, solo-trained spectral baseline."""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np

from separator import (active_frames, export, frames, load_model, read_wav, spectrum,
                       staged_directory, window, write_pcm)
from session import RATE, si_sdr, track

KIT = Path(__file__).parent / "evidence/session/kit"
SEEDS = (39103, 41089, 59671, 63313, 71861)
LEVELS = (None, 24, 12, 6, 0)


def static_mask(model):
    profiles = []
    for label in model.labels:
        clips = sorted((KIT / "solo" / label).glob("*.wav"))
        examples = [active_frames(read_wav(clip)[1], model.size) for clip in clips]
        profile = np.concatenate(examples, axis=1).mean(axis=1)
        profiles.append(profile / np.linalg.norm(profile))
    power = np.asarray(profiles) ** 2
    return power / np.maximum(power.sum(axis=0), 1e-30)


def baseline_split(wave, size, masks):
    win = window(size)
    spec = spectrum(frames(wave[:, None], size), win)[:, 0, :]
    hop = size // 4
    padded_length = size + (len(spec) - 1) * hop
    result = np.zeros((len(masks), padded_length))
    normalizer = np.zeros(padded_length)
    for j, frame in enumerate(spec):
        sl = slice(j * hop, j * hop + size)
        result[:, sl] += np.fft.irfft(frame * masks, n=size) * win
        normalizer[sl] += win ** 2
    keep = slice(size // 2, size // 2 + len(wave))
    return result[:, keep] / normalizer[keep]


def arrangement(labels, seed):
    rng = np.random.default_rng(seed)
    sources = []
    for label in labels:
        # Each seed changes the hits, timing, velocity and noise realization.
        steps = np.arange(32)
        if label == "kick":
            selected = ((steps % 8) == 0) | (rng.random(32) < .09)
        elif label == "snare":
            selected = ((steps % 8) == 4) | (rng.random(32) < .08)
        else:
            selected = ((steps % 2) == 0) | (rng.random(32) < .18)
        typical = {"kick": .6, "snare": .52, "hat": .32}[label]
        beats = [(s / 4, typical * rng.uniform(.52, 1.)) for s in steps[selected]]
        sources.append(track(label, beats, rng, RATE * 4))
    white = rng.standard_normal(RATE * 4)
    freq = np.fft.rfftfreq(len(white), d=1 / RATE)
    # Pink-ish stationary background: 1/f power above 40 Hz, same realization for each SNR.
    noise = np.fft.irfft(np.fft.rfft(white) / np.sqrt(np.maximum(freq, 40)))
    noise -= noise.mean()
    noise /= np.sqrt(np.mean(noise ** 2))
    return np.asarray(sources), noise


def run(destination):
    model = load_model(KIT / "kit.npz")
    masks = static_mask(model)
    rows = []
    with staged_directory(destination) as output:
        for seed in SEEDS:
            truth, noise = arrangement(model.labels, seed)
            dry = truth.sum(axis=0)
            for level in LEVELS:
                noise_rms = 0 if level is None else np.sqrt(np.mean(dry ** 2)) * 10 ** (-level / 20)
                mix = dry + noise_rms * noise
                gain = .8 / np.max(np.abs(mix))
                with tempfile.TemporaryDirectory(dir=output) as tmp:
                    work = Path(tmp)
                    write_pcm(work / "mix.wav", RATE, mix * gain)
                    x = read_wav(work / "mix.wav")[1][:, 0]
                    fixed = baseline_split(x, model.size, masks)
                    io = export(model, work / "mix.wav", work / "nmf")
                    example = seed == SEEDS[0] and level == 6
                    if example:
                        shutil.copyfile(work / "mix.wav", output / "mix-6dB.wav")
                    fixed_remix = np.zeros_like(x)
                    for i, label in enumerate(model.labels):
                        ref = truth[i] * gain
                        write_pcm(work / "static.wav", RATE, fixed[i])
                        fixed_pcm = read_wav(work / "static.wav")[1][:, 0]
                        fixed_remix += fixed_pcm
                        nmf_file = work / "nmf" / (label + ".wav")
                        nmf = read_wav(nmf_file)[1][:, 0]
                        rows.append(dict(seed=seed, snr_db=level, label=label,
                                         mixture_db=si_sdr(ref, x), static_db=si_sdr(ref, fixed_pcm),
                                         nmf_db=si_sdr(ref, nmf), nmf_remix_error=io["pcm_sum_peak_error"]))
                        if example and label == "hat":
                            write_pcm(output / "hat-truth.wav", RATE, ref)
                            shutil.copyfile(nmf_file, output / "hat-nmf.wav")
                            shutil.copyfile(work / "static.wav", output / "hat-static.wav")
                    for row in rows[-len(model.labels):]:
                        row["static_remix_error"] = float(np.max(np.abs(fixed_remix - x)))
        summary = []
        for level in LEVELS:
            group = [r for r in rows if r["snr_db"] == level]
            delta = [r["nmf_db"] - r["static_db"] for r in group]
            summary.append(dict(snr_db=level, n=len(group),
                                median_static_db=float(np.median([r["static_db"] for r in group])),
                                median_nmf_db=float(np.median([r["nmf_db"] for r in group])),
                                median_paired_delta_db=float(np.median(delta)),
                                worst_paired_delta_db=float(min(delta)),
                                nmf_wins=int(sum(d > 0 for d in delta))))
        report = dict(seeds=SEEDS, levels_db=LEVELS, labels=model.labels, summary=summary, observations=rows)
        (output / "curve.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", help="new folder for scores and a 6 dB example")
    print(json.dumps(run(parser.parse_args().output), indent=2))
