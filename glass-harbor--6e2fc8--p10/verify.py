"""Black-box release and parameter checks, with no synthesis implementation imports."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (24000, 2, 2)
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(float) / 32768


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(args, good=True):
    result = subprocess.run([sys.executable, str(ROOT / "render.py"), *args], capture_output=True, text=True)
    assert (result.returncode == 0) == good, (result.stdout, result.stderr)
    return result


def amplitude(data):
    return np.sqrt(np.mean(data ** 2))


def dominant(x):
    n = len(x)
    q = np.abs(np.fft.rfft(x * np.hanning(n), n * 4))
    return np.argmax(q) * 24000 / (4 * n)


def main():
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        run(["--out", str(work)])
        shipped = ROOT / "release"
        for name in ("01-soundings.wav", "02-chain-ferry.wav", "03-afterimage.wav", "event-sheet.csv", "parts.pdf"):
            assert checksum(work / name) == checksum(shipped / name), name
        sheet = list(csv.DictReader((work / "event-sheet.csv").read_text().splitlines()))
        assert len(sheet) == 62 and len({e["id"] for e in sheet}) == 62
        for length, name in ((38, "01-soundings"), (39, "02-chain-ferry"), (40, "03-afterimage")):
            x = read_wav(work / (name + ".wav"))
            assert len(x) == length * 24000 and .2 < np.max(abs(x)) < .90
            assert np.max(abs(x[-480:])) < .001
            assert amplitude(x[:, 0] - x[:, 1]) > .03
        print("Three stereo WAVs, 62 distinct event rows, PDF, exact clean rebuild: OK")
        album = json.loads((ROOT / "album.json").read_text())
        album["scenes"] = [{"id": "probe", "seconds": 5, "room": 0, "title": "Probe", "cue": "One exposed bowl."}]
        album_path = work / "album.json"
        score_path = work / "score.csv"
        album_path.write_text(json.dumps(album))
        row = {k: v for k, v in sheet[0].items() if k not in ("contact_end_s", "hz")}
        row.update(scene="probe", id="fixed", voice="keel", start_s=.2, hold_s=3.2,
                   dry_note="A4", water=0, gesture="circle", pressure=.6, detune_cents=0)
        def render(**changes):
            with score_path.open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=row)
                w.writeheader()
                w.writerow({**row, **changes})
            args = ["--album", str(album_path), "--score", str(score_path), "--out", str(work)]
            run(args)
            return read_wav(work / "probe.wav")
        def interior(signal):
            return signal[24000:72000, 0]
        dry = render()
        filled = render(water=.9)
        tuned = render(detune_cents=30)
        catch = render(gesture="catch")
        right = render(voice="lamp")
        f0, f1, f2 = [dominant(interior(z)) for z in (dry, filled, tuned)]
        # A4 and 30-cent shift are external pitch oracles. Water test uses only
        # direction and perceptible magnitude; it does not reuse the water law.
        assert abs(f0 - 440) < 1 and f0 - f1 > 40 and abs(f2 / f0 - 2 ** (30 / 1200)) < .002
        assert amplitude(dry[:, 0]) > amplitude(dry[:, 1]) * 3
        assert amplitude(right[:, 1]) > amplitude(right[:, 0]) * 3
        assert amplitude(catch[6000:8400]) > amplitude(dry[6000:8400]) * 4
        assert not np.array_equal(dry, filled)
        print(f"Independent FFT, A4 dry / water .9 / +30 cents: {f0:g}, {f1:g}, {f2:g} Hz")
        print("Opposite sides exceed 3:1 level ratio; catch attacks faster than circle: OK")
        before = checksum(work / "probe.wav")
        score_path.write_text(score_path.read_text().replace("circle", "unknown"))
        args = ["--album", str(album_path), "--score", str(score_path), "--out", str(work)]
        assert "row 2" in run(args, False).stderr and checksum(work / "probe.wav") == before
        print("Invalid gesture refused with a row location and existing WAV preserved: OK")


if __name__ == "__main__":
    main()
