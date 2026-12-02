"""Run inside the P15 project, or pass its directory as the sole argument."""
from collections import defaultdict
from itertools import groupby, product
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

import numpy as np


def fold(path):
    return tuple(symbol for symbol, _ in groupby(path) if symbol)


def check_matrices():
    from ctc import forced_path, prefix_beam, sequence_log_mass

    generator = np.random.default_rng(202622)
    matrices = paths = transcripts = 0
    largest_mass_error = largest_path_error = 0.
    for frames in range(7):
        cases = [generator.dirichlet([1.3, .7, 2.0], frames)]
        if frames:
            sparse = generator.integers(0, 4, (frames, 3))
            sparse[np.all(sparse == 0, axis=1), 0] = 1
            cases.extend([sparse / sparse.sum(1)[:, None], np.resize(np.eye(3), (frames, 3))])

        for matrix in cases:
            matrices += 1
            sums = defaultdict(float)
            maxima = defaultdict(float)
            for path in product(range(3), repeat=frames):
                mass = math.prod(matrix[t, c] for t, c in enumerate(path))
                if mass > 0:
                    key = fold(path)
                    sums[key] += mass
                    maxima[key] = max(maxima[key], mass)
                paths += 1

            full = dict(prefix_beam(matrix, 4096))
            assert full.keys() == sums.keys()
            for key, retained in prefix_beam(matrix, 2):
                assert math.exp(retained) <= sums[key] + 1e-13

            for size in range(frames + 2):
                for key in product((1, 2), repeat=size):
                    transcripts += 1
                    exact = sequence_log_mass(matrix, key)
                    if key not in sums:
                        assert exact == -math.inf
                        try:
                            forced_path(matrix, key)
                        except ValueError:
                            continue
                        raise AssertionError(f"unexpected alignment for {key}")
                    chosen = forced_path(matrix, key)
                    assert fold(chosen) == key
                    best = math.prod(matrix[t, c] for t, c in enumerate(chosen))
                    largest_path_error = max(largest_path_error, abs(best - maxima[key]))
                    largest_mass_error = max(largest_mass_error, abs(math.exp(exact) - sums[key]),
                                             abs(math.exp(full[key]) - sums[key]))

    assert max(largest_mass_error, largest_path_error) < 1e-12
    return dict(matrices=matrices, paths=paths, transcripts=transcripts,
                largest_mass_error=largest_mass_error, largest_best_path_error=largest_path_error)


def check_cli(project, work):
    model = project / "examples/frame-model.json"
    sample = project / "examples/repeat.wav"

    def cli(*args, expect=0):
        cmd = [sys.executable, "-B", str(project / "ledger.py"), *map(str, args)]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=work)
        assert result.returncode == expect, (cmd, result.returncode, result.stderr)
        assert "Traceback" not in result.stderr
        return result

    error_cases = 0
    for operation in ("decode", "synth"):
        for existing in (False, True):
            out = work / f"{operation}-{existing}.out"
            original = b"private-previous-result\n"
            if existing:
                out.write_bytes(original)
            for force in (False, True):
                for bad in (work/"missing"/"target", work):
                    if operation == "decode":
                        args = ["decode", model, sample, "--frames", out, "--json", bad]
                    else:
                        args = ["synth", "CGGC", out, "--truth", bad]
                    if force:
                        args.append("--force")
                    before = set(work.iterdir())
                    cli(*args, expect=2)
                    assert set(work.iterdir()) == before
                    assert out.exists() == existing
                    assert not existing or out.read_bytes() == original
                    error_cases += 1

    for count in (0, 1):
        path = work / f"{count}.wav"
        with wave.open(str(path), "wb") as out:
            out.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
            out.writeframes(b"\0\0" * count)
        if count == 0:
            assert "nonempty" in cli("decode", model, path, expect=2).stderr
        else:
            for target in ("", "CC"):
                report = json.loads(cli("decode", model, path, "--check-notes", target).stdout)
                assert report["frames"] == 1 and report["alignment"][-1]["end_s"] == 1 / 8000
                checked = report["checked_score"]
                assert checked["possible"] == (target == "")
                if target == "CC":
                    assert checked["exact_log_mass"] is None and checked["alignment"] == []

    report = json.loads(cli("decode", model, sample, "--check-notes", "CC D A G E",
                            "--frames", work/"frames.csv").stdout)
    score = report.pop("checked_score")
    assert score["possible"] and score["notes"] == "CCDAGE"
    truth = json.loads((project / "examples/repeat.truth.json").read_text())["alignment"]
    assert score["alignment"] == report["alignment"] == truth
    assert score["exact_log_mass"] == report["candidates"][0]["exact_log_mass"]
    assert report == json.loads((project / "examples/repeat.decode.json").read_text())
    assert report["model_sha256"] == hashlib.sha256(model.read_bytes()).hexdigest()
    assert (work / "frames.csv").read_bytes() == (project / "examples/repeat.frames.csv").read_bytes()

    cli("synth", "A G G E D C", work/"score.wav", "--seed", 83, "--truth", work/"truth.json")
    cli("train", work/"model.json", "--seed", 18371, "--phrases", 48)
    assert model.read_bytes() == (work/"model.json").read_bytes()
    cli("decode", work/"model.json", work/"score.wav", "--beam", 24, "--top", 5,
        "--frames", work/"my-frames.csv", "--json", work/"report.json")
    assert json.loads((work/"report.json").read_text())["candidates"][0]["notes"] == "AGGEDC"

    counterexample = project / "examples/noisy-dd.wav"
    scores = []
    for width in (1, 2):
        result = cli("decode", model, counterexample, "--beam", width, "--top", width,
                     "--check-notes", "DDAGDE")
        report = json.loads(result.stdout)
        assert [c["notes"] for c in report["candidates"]] == ["DGDAGDE", "DDAGDE"][:width]
        checked = report["checked_score"]
        assert checked["possible"] and checked["notes"] == "DDAGDE"
        repeats = [(s["start_frame"], s["end_frame"]) for s in checked["alignment"] if s["label"] == "D"]
        assert repeats[:2] == [(3, 10), (14, 28)]
        scores.append(checked["exact_log_mass"])
    assert scores[0] == scores[1] and abs(scores[0] + 1.0424625532092138) < 1e-12
    return dict(failed_exports_preserved=error_cases, original_and_retrained=["CCDAGE", "AGGEDC"],
                noisy_reference="DDAGDE", checked_log_mass=scores[0], zero_sample_exit=2,
                one_sample_end_s=1/8000)


if __name__ == "__main__":
    project = (Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()).resolve()
    sys.path.insert(0, str(project))
    sys.dont_write_bytecode = True
    with TemporaryDirectory() as temporary:
        results = dict(exhaustive=check_matrices(), command_line=check_cli(project, Path(temporary)))
    print(json.dumps(results, ensure_ascii=False, indent=2))
