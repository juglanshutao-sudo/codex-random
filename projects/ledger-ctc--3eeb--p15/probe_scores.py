"""Reproduce exact CTC scoring against enumeration and a frozen, noisy repeat."""
from collections import defaultdict
import hashlib
import io
from itertools import product
import json
import math
from pathlib import Path

import numpy as np

from ctc import collapse, sequence_log_mass
from ledger import decode, load_model, spans
from tones import read_wave, synthesize, write_wave

ROOT = Path(__file__).resolve().parent


def audit():
    rng = np.random.default_rng(982)
    tested = 0
    path_count = 0
    max_error = 0.
    for frames in range(1, 7):
        matrix = rng.dirichlet([1., 1., 1.], size=frames)
        expected = defaultdict(float)
        for path in product(range(3), repeat=frames):
            expected[collapse(path)] += math.prod(matrix[t, c] for t, c in enumerate(path))
            path_count += 1
        for notes, total in expected.items():
            observed = math.exp(sequence_log_mass(matrix, notes))
            max_error = max(max_error, abs(observed - total))
            tested += 1
    if max_error > 1e-12:
        raise ValueError(f"exact forward score disagrees with enumeration by {max_error}")

    notes = "DDAGDE"
    seed = 1914018
    noisy = ROOT / "examples/noisy-dd.wav"
    samples, truth = synthesize(notes, seed, noise=.20)
    buffer = io.BytesIO()
    write_wave(buffer, samples)
    raw = noisy.read_bytes()
    if buffer.getvalue() != raw:
        raise ValueError("noisy WAV differs from the frozen generator recipe")
    waveform = read_wave(noisy)
    model, digest = load_model(ROOT / "examples/frame-model.json")
    comparisons = []
    for width in (1, 2, 24):
        report, _, _, _ = decode(model, waveform, width, min(3, width), notes)
        checked = report["checked_score"]
        if "".join(s["label"] for s in checked["alignment"] if s["label"] != "_") != notes:
            raise ValueError("forced path did not recover the supplied score")
        comparisons.append(dict(beam=width, retained_mass=report["retained_mass"],
                                candidates=report["candidates"],
                                checked_exact_log_mass=checked["exact_log_mass"]))
    return dict(enumerated_paths=path_count, scored_transcripts=tested,
                max_absolute_probability_error=max_error, model_sha256=digest,
                recording_sha256=hashlib.sha256(raw).hexdigest(), seed=seed, noise_sd=.20,
                cents=25, reference=notes, comparisons=comparisons,
                reference_alignment=spans(truth,len(waveform)),
                checked_alignment=checked["alignment"])


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
