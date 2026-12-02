"""Original synthesized drum kit and a repeatable, held-out listening session."""
import json

import numpy as np
from scipy.signal import butter, sosfilt

from separator import export, fit, load_model, read_wav, save_model, staged_directory, write_pcm

RATE = 16000


def hit(kind, rng):
    t = np.arange(int(RATE * .37)) / RATE
    noise = rng.standard_normal(len(t))
    tuning = rng.uniform(.94, 1.06)
    attack = 1 - np.exp(-t / .0008)
    if kind == "kick":
        phase = 2 * np.pi * tuning * (52 * t + 2.4 * (1 - np.exp(-t / .021)))
        body = np.sin(phase) * np.exp(-t / .072)
        click = noise * .09 * np.exp(-t / .004)
        wave = body + click
    elif kind == "snare":
        wire = sosfilt(butter(2, [520, 3500], btype="bandpass", fs=RATE, output="sos"), noise)
        body = .55 * np.sin(2 * np.pi * 196 * tuning * t) * np.exp(-t / .048)
        wave = body + wire * np.exp(-t / .046)
    else:
        sizzle = sosfilt(butter(4, 4750, btype="highpass", fs=RATE, output="sos"), noise)
        metal = sum(np.sin(2 * np.pi * f * tuning * t) for f in (5257, 6191, 7117)) * .12
        wave = (metal + sizzle) * np.exp(-t / rng.uniform(.024, .043))
    wave *= attack
    return wave / np.max(np.abs(wave))


def track(kind, beats, rng, length):
    signal = np.zeros(length)
    for beat, amplitude in beats:
        start = round((.055 + .455 * beat + rng.uniform(-.001, .001)) * RATE)
        sample = hit(kind, rng)
        tail = min(length - start, len(sample))
        signal[start:start + tail] += sample[:tail] * amplitude
    return signal


def si_sdr(reference, estimate):
    """Zero-mean SI-SDR. Capped at +/-120 dB for exact matches or zero projection."""
    ref = np.asarray(reference).ravel()
    est = np.asarray(estimate).ravel()
    ref = ref - ref.mean()
    est = est - est.mean()
    energy = np.sum(ref ** 2)
    if energy < 1e-16:
        raise ValueError("SI-SDR needs a non-silent reference")
    projection = ref * (np.sum(ref * est) / energy)
    target = np.sum(projection ** 2)
    residual = np.sum((est - projection) ** 2)
    if target == 0:
        return -120.
    return float(np.clip(10 * np.log10(target / max(residual, 1e-30)), -120, 120))


def fixture(folder, ambiguous):
    train = folder / "solo"
    truth = folder / "truth"
    truth.mkdir(parents=True)
    labels = ["kick", "snare", "hat"] if not ambiguous else ["left_drum", "right_drum"]
    kinds = labels if not ambiguous else ["snare", "snare"]
    events = [
        [(b, .64 if b % 1 == 0 else .47) for b in (0, 1.5, 2, 3.75, 4, 5.5, 6, 7.5)],
        [(b, .58 if b % 1 == 0 else .27) for b in (1, 2.75, 3, 4.75, 5, 6.75, 7)],
        [(b / 2, .34 if b % 2 == 0 else .22) for b in range(16)],
    ]
    length = RATE * 4
    sources = []
    for j, (label, kind) in enumerate(zip(labels, kinds)):
        sub = train / label
        sub.mkdir(parents=True)
        # Identical training recordings in the ambiguous condition intentionally erase label cues.
        training_rng = np.random.default_rng(101 + (0 if ambiguous else j))
        for k in range(4):
            write_pcm(sub / f"solo-{k + 1}.wav", RATE, hit(kind, training_rng) * .56)
        testing_rng = np.random.default_rng(881 + j)
        sources.append(track(kind, events[j], testing_rng, length))
    summed = np.sum(sources, axis=0)
    gain = .82 / np.max(np.abs(summed))
    write_pcm(folder / "mix.wav", RATE, summed * gain)
    for label, source in zip(labels, sources):
        write_pcm(truth / (label + ".wav"), RATE, source * gain)


def evaluate(folder):
    _, mix = read_wav(folder / "mix.wav")
    results = {}
    for ref in sorted((folder / "truth").glob("*.wav")):
        _, truth = read_wav(ref)
        _, stem = read_wav(folder / "stems" / ref.name)
        baseline = si_sdr(truth, mix)
        score = si_sdr(truth, stem)
        results[ref.stem] = dict(mixture_si_sdr_db=round(baseline, 3),
                                 stem_si_sdr_db=round(score, 3),
                                 improvement_db=round(score - baseline, 3))
    return results


def demo(directory):
    with staged_directory(directory) as path:
        report = {}
        for case in ("kit", "identical-timbre"):
            folder = path / case
            fixture(folder, ambiguous=case == "identical-timbre")
            model_path = folder / "kit.npz"
            save_model(model_path, fit(folder / "solo"))
            io = export(load_model(model_path), folder / "mix.wav", folder / "stems")
            report[case] = {"separation": evaluate(folder), "export": io}
        (path / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
