"""Rehearsal-level tests through the CLI, with independent WAV/TSV reading."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"


def run(*args, error=False):
    proc = subprocess.run([sys.executable, "-B", ROOT / "canon.py", *args], text=True, capture_output=True)
    assert proc.returncode == (2 if error else 0), (proc.returncode, proc.stderr)
    return proc.stderr.strip() if error else json.loads(proc.stdout)


def audio(path):
    with wave.open(str(path)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (32000, 2, 2)
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("int32").reshape(-1, 2)


def table(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def aligned(out, record):
    mix = audio(out / "ensemble.wav")
    stems = [audio(out / p["file"]) for p in record["parts"]]
    assert all(s.shape == (record["frames"], 2) for s in stems)
    err = np.max(np.abs(np.sum(stems, axis=0) - mix))
    assert err <= (len(stems) + 1) / 2
    return mix, stems, err


with tempfile.TemporaryDirectory(dir=ROOT) as temp:
    tmp = Path(temp)
    out = tmp / "window"
    record = run("rehearse", DEMO, out, "--anchor", "1", "--before", "1.25", "--after", "1.5")
    assert record == json.loads((ROOT / "rehearsal-A" / "rehearsal.json").read_text())
    assert record["meetings"][0]["clip_frame"] == 40000
    mix, stems, err = aligned(out, record)
    print("A window: frames", len(mix), "anchor frame", record["meetings"][0]["clip_frame"], "sum-vs-mix max LSB", err)
    for part, s, wanted in zip(record["parts"], stems, [880, 440, 220]):
        # Anchor A is a long isolated pitch. FFT each solo after its attack.
        segment = s[42000:48000].mean(axis=1)
        peak = np.argmax(abs(np.fft.rfft(segment * np.hanning(len(segment))))) * 32000 / len(segment)
        assert abs(peak - wanted) <= 32000 / len(segment)
        print(f'{part["voice"]} solo: dominant frequency {peak:.3f} Hz, expected {wanted}')
    original = audio(DEMO / "audition.wav")[record["first_frame"]:record["stop_frame_exclusive"]]
    x = original.astype(float)
    scale = np.sum(x * mix) / np.sum(x * x)
    residual = float(np.max(abs(x * scale - mix)))
    assert residual < 2 and abs(mix[0]).max() > 1
    print(f"carry-in: first stereo sample {mix[0].tolist()}, gain-scaled full WAV vs clip max error {residual:.4f} LSB")

    rows = table(out / "approach.tsv")
    spreads = {r["position"]: float(r["same_beat_spread_ms"]) for r in rows}
    assert spreads == {"before": 564.583333, "meeting": 0.0, "after": 651.5625}
    source = table(DEMO / "events.tsv")
    for row in rows:
        matches = [r for r in source if r["voice"] == row["voice"] and float(r["beat"]) == float(row["theme_beat"])]
        assert len(matches) == 1 and matches[0]["on_tick"] == row["on_tick"]
    print("same theme note, inter-voice onset spreads (ms):", spreads)
    full = tmp / "full"
    complete = run("rehearse", DEMO, full)
    f_mix, _, f_err = aligned(full, complete)
    assert len(f_mix) == 399040 and len(complete["meetings"]) == 2
    assert np.array_equal(f_mix, audio(DEMO / "audition.wav"))
    print("full rehearsal: 399040 frames, 2 meetings, exact original mix, stem-sum max LSB", f_err)

    spec = json.loads((DEMO / "score.json").read_text())
    spec["voices"][0]["profiles"][0] = list(reversed(spec["voices"][0]["profiles"][0]))
    variation = tmp / "different.json"
    variation.write_text(json.dumps(spec))
    new_take = tmp / "new-take"
    run("render", variation, new_take)
    new_rehearsal = tmp / "new-rehearsal"
    changed = run("rehearse", new_take, new_rehearsal, "--anchor", "1")
    after = table(new_rehearsal / "approach.tsv")
    for old, new in zip(rows, after):
        if old["voice"] == "Glass" and old["position"] == "before":
            assert old["on_tick"] != new["on_tick"]
            print("Glass curve reversed: predecessor", old["on_tick"], "->", new["on_tick"])
        else:
            assert old["on_tick"] == new["on_tick"]
    assert record["meetings"] == changed["meetings"]
    print("all three main attacks preserve tick", changed["meetings"][0]["midi_tick"])
    for flags in [("--anchor", "0"), ("--before", "2"), ("--anchor", "1", "--after", "nan")]:
        dest = tmp / "rejected"
        print(run("rehearse", DEMO, dest, *flags, error=True))
        assert not dest.exists()
    damaged = tmp / "damaged"
    shutil.copytree(DEMO, damaged)
    with (damaged / "audition.wav").open("ab") as f:
        f.write(b"x")
    dest = tmp / "refused"
    print("altered source ->", run("rehearse", damaged, dest, error=True))
    assert not dest.exists()
