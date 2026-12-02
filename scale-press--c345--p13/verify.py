"""Black-box CLI tests and an independent spectral measurement of decoded PCM."""
import array
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import wave

HERE = Path(__file__).resolve().parent
EX = HERE / "examples"
EVIDENCE = HERE / "evidence"


def run(*args, fail=False):
    proc = subprocess.run([sys.executable, str(HERE / "scale_press.py"), *args],
                          text=True, capture_output=True)
    assert proc.returncode == (2 if fail else 0), (args, proc.stdout, proc.stderr)
    if fail:
        assert "错误：" in proc.stderr and "Traceback" not in proc.stderr, proc.stderr
        return proc.stderr.strip()
    return proc.stdout


def decode(path):
    with wave.open(str(path)) as wav:
        assert (wav.getsampwidth(), wav.getnchannels(), wav.getframerate()) == (2, 1, 32000)
        samples = array.array("h", wav.readframes(wav.getnframes()))
        if sys.byteorder != "little":
            samples.byteswap()
        return samples


def strongest_peaks(samples, count):
    # Downsample the low-frequency reference probe to 2 kHz, apply a Hann window,
    # then search all 40–800 Hz without using the expected pitches as seeds.
    data = samples[::16]
    windowed = [v * (0.5 - 0.5 * math.cos(math.tau * i / (len(data) - 1)))
                for i, v in enumerate(data)]

    def power(hz):
        coeff = 2 * math.cos(math.tau * hz / 2000)
        prev = prevprev = 0
        for val in windowed:
            prev, prevprev = val + coeff * prev - prevprev, prev
        return prev ** 2 + prevprev ** 2 - coeff * prev * prevprev

    coarse = {hz: power(hz) for hz in range(40, 801)}
    peaks = [hz for hz in range(41, 800) if coarse[hz - 1] <= coarse[hz] > coarse[hz + 1]]
    peaks.sort(key=coarse.get, reverse=True)
    result = []
    for candidate in peaks[:count]:
        # Maximise local windowed power, independent of the synthesizer or its schedule.
        lo, hi = candidate - 1, candidate + 1
        for _ in range(24):
            a, b = (2 * lo + hi) / 3, (lo + 2 * hi) / 3
            if power(a) < power(b):
                lo = a
            else:
                hi = b
        result.append((lo + hi) / 2)
    return sorted(result)


def verify(tmp):
    project, audio = tmp / "draft.spress", tmp / "draft.wav"
    scale, score = tmp / "source.scl", tmp / "source.score"
    shutil.copy(EX / "river.scl", scale)
    shutil.copy(EX / "river.score", score)
    run("pack", scale, score, project)
    assert project.read_bytes() == (EVIDENCE / "river.spress").read_bytes()
    scale.unlink()
    score.unlink()
    assert run("inspect", project) == (EVIDENCE / "river-pitches.txt").read_text()
    run("render", project, audio)
    assert audio.read_bytes() == (EVIDENCE / "river.wav").read_bytes()
    sample_hash = hashlib.sha256(audio.read_bytes()).hexdigest()
    samples = decode(audio)
    assert len(samples) == round(11 * 60 / 108 * 32000)
    assert not any(samples[round(3 * 60 / 108 * 32000):round(4 * 60 / 108 * 32000)])
    assert 15000 < max(samples) < 30000

    # Expected values derived as fractions on paper, including a descending scale slot.
    scale.write_bytes(b"! scale\r\nEtud\xe9\r\n4\r\n182.403712 cents\r\n3/2 fifth\r\n2\r\n3/1\r\n")
    score.write_text("root = 180\nbpm = 60\n" + "\n".join(f"1 {n}" for n in
                     ("-4", "-1", "0", "1", "2", "4", "-1,1,4", ".")))
    run("pack", scale, score, project)
    run("render", project, audio)
    samples = decode(audio)
    gold = [[60], [120], [180], [200], [270], [540], [120, 200, 540]]
    note_names = ["-4", "-1", "0", "1", "2", "4", "-1,1,4"]
    rows = []
    for i, expected in enumerate(gold):
        mid = samples[i * 32000 + 1600:(i + 1) * 32000 - 1600]
        measured = strongest_peaks(mid, len(expected))
        for hz, actual in zip(expected, measured, strict=True):
            cents = 1200 * math.log2(actual / hz)
            assert abs(cents) < 0.1, (i, actual, cents)
            rows.append(dict(degrees=note_names[i], expected_hz=hz, observed_hz=round(actual, 6),
                             error_cents=round(cents, 6)))
    assert not any(samples[-32000:])

    # Bent degree and non-monotone scale with signed cents are allowed.
    scale.write_text("\n3\n100.0\n-100.0\n2\n")
    score.write_text("root=200\n1 2\n")
    run("pack", scale, score, project)
    assert "188.7749" in run("inspect", project)
    original = project.read_bytes()
    errors = {}
    for case, malformed in {"denominator": "1/0 1", "frequency": "1 99999",
                            "gain": "1 1 nan", "beats": "0 1",
                            "arity": "1 1 x y", "empty": "# empty"}.items():
        score.write_text(malformed)
        errors[case] = run("pack", scale, score, project, fail=True)
        assert project.read_bytes() == original
    errors["overwrite_input"] = run("render", project, project, fail=True)
    assert project.read_bytes() == original
    data = json.loads(project.read_text())
    data["format"] = "unknown"
    project.write_text(json.dumps(data))
    before = audio.read_bytes()
    errors["version"] = run("render", project, audio, fail=True)
    assert audio.read_bytes() == before
    score.write_text("1 0")
    scale.write_text("Wrong\n2\n2/1\n")
    errors["count"] = run("pack", scale, score, project, fail=True)
    return dict(example_frames=round(11 * 60 / 108 * 32000), example_sha256=sample_hash,
                measured_spectrum=rows, invalid_input_messages=errors,
                archive_reopened_without_sources=True, rests_silent=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        print(json.dumps(verify(Path(directory)), ensure_ascii=False, indent=2))
