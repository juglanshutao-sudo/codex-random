"""Read back distributed evidence, regenerate every clip, and reconcile all denominators."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from signals import cases, load_wav, synthesize, RATE
from study import run


def main():
    evidence = Path(__file__).parent / "evidence" / "reference"
    seed = json.loads((evidence / "environment.json").read_text())["seed"]
    with (evidence / "cases.csv").open() as source:
        rows = list(csv.DictReader(source))
    with (evidence / "summary.csv").open() as source:
        summaries = list(csv.DictReader(source))
    counts = Counter((r["case"], r["method"]) for r in rows)
    grid = list(cases())
    labels = {(c.id, m) for c in grid for m in ("yin", "acf")}
    assert counts == Counter(labels)
    by_case = {r["case"]: r for r in rows if r["method"] == "yin"}
    for case in grid:
        row = by_case[case.id]
        pcm, _ = synthesize(case, seed)
        assert hashlib.sha256(pcm.tobytes()).hexdigest() == row["pcm_sha256"]
        if row["wav"]:
            readback = load_wav(evidence / row["wav"])
            assert len(readback) == RATE and np.array_equal(readback, pcm)
    for summary in summaries:
        subset = [r for r in rows if r["method"] == summary["method"] and
                  (summary["kind"] == "ALL" or summary["kind"] == r["kind"])]
        assert int(summary["n"]) == len(subset)
        assert int(summary["voiced"]) == sum(bool(r["reference_hz"]) for r in subset)
        assert int(summary["unvoiced"]) == sum(not r["reference_hz"] for r in subset)
        outcomes = Counter(r["outcome"] for r in subset)
        for name in ("correct", "miss", "other_pitch", "octave_up", "octave_down", "correct_unvoiced", "false_alarm"):
            assert int(summary[name]) == outcomes[name]
    # Check physical label construction from a spectrally independent operation.
    # Whole-second central 0.5 s is exactly 98 cycles for the representative 196 Hz case.
    def partial_amplitudes(name):
        pcm = load_wav(evidence / "wav" / f"{name}-p3-r1.wav").astype(float)
        spectrum = abs(np.fft.rfft(pcm[4000:12000]))
        return spectrum[98*np.arange(1, 7)] / max(spectrum)
    missing = partial_amplitudes("missing_f0")
    even = partial_amplitudes("even_only")
    weak = partial_amplitudes("weak_odd")
    assert missing[0] < 0.0001 and min(missing[1:3]) > 0.3
    assert max(even[::2]) < 0.0001 and max(weak[::2]) > 0.03
    with TemporaryDirectory(dir=Path(__file__).parent) as directory:
        other = Path(directory)
        run(other, seed)
        for file in evidence.rglob("*"):
            if file.is_file() and file.name != "environment.json":
                assert file.read_bytes() == (other / file.relative_to(evidence)).read_bytes(), file
    print(f"{len(grid)} PCM hashes, {len(rows)} case/method pairs, {len(summaries)} summary rows, "
          "three harmonic-spectrum checks and bytewise reproduction verified.")


if __name__ == "__main__":
    main()
