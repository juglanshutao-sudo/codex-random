"""Black-box verification via the same command line used for composing."""
import io
import json
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EX = ROOT / "examples"
START = EX / "lanterns.json"
VARIANT = EX / "variation.json"


def run(*args, ok=True):
    cmd = [sys.executable, "-B", str(ROOT / "bead.py"), *map(str, args)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == (0 if ok else 2), (cmd, result.stdout, result.stderr)
    return result.stdout if ok else result.stderr


def read_number(stream):
    value = 0
    while True:
        byte = stream.read(1)[0]
        value = value * 128 + byte % 128
        if byte < 128:
            return value


def read_track(raw):
    stream = io.BytesIO(raw)
    tick = 0
    events = []
    while stream.tell() < len(raw):
        tick += read_number(stream)
        status = stream.read(1)[0]
        if status == 255:
            tag = stream.read(1)[0]
            data = stream.read(read_number(stream))
            events.append((tick, tag, data))
        elif status >> 4 == 12:
            events.append((tick, status, stream.read(1)))
        else:
            assert status >> 4 in (8, 9)
            events.append((tick, status, stream.read(2)))
    assert events[-1][1:] == (47, b"")
    return events


def decode_midi(path):
    raw = path.read_bytes()
    assert raw[:8] == b"MThd\x00\x00\x00\x06"
    fmt, count, ticks = struct.unpack(">HHH", raw[8:14])
    assert (fmt, ticks) == (1, 480)
    index = 14
    tracks = []
    for _ in range(count):
        assert raw[index:index+4] == b"MTrk"
        size = int.from_bytes(raw[index+4:index+8], "big")
        tracks.append(read_track(raw[index+8:index+8+size]))
        index += 8 + size
    assert index == len(raw)
    return tracks


def verify_midi(path, score, grid):
    conductor, *parts = decode_midi(path)
    assert int.from_bytes(conductor[0][2], "big") == round(60_000_000 / score["bpm"])
    assert len(parts) == len(grid)
    for i, events in enumerate(parts):
        setup, on, off = [], [], []
        for t, status, data in events:
            if status in (3, 47):
                continue
            assert status % 16 == (i if i < 9 else i + 1)
            {12: setup, 9: on, 8: off}[status >> 4].append((t, *data))
        voice = score["voices"][i]
        notes = [score["palette"][s] + 12 * voice["octave"] for s in grid[i]]
        assert setup == [(0, voice["program"])]
        assert on == [(j*480, x, voice["velocity"]) for j, x in enumerate(notes)]
        assert off == [(j*480+408, x, 0) for j, x in enumerate(notes)]
        assert events[-1][0] == len(notes) * 480


def verify_pcm(path):
    with wave.open(str(path)) as wav:
        rate = wav.getframerate()
        assert (wav.getnchannels(), wav.getsampwidth(), rate) == (1, 2, 32000)
        raw = wav.readframes(wav.getnframes())
    boundaries = [round(i * rate * 60 / 132) for i in range(7)]
    sep = boundaries[-1]
    other = sep + boundaries[1]
    assert len(raw) == 2 * (other + sep)
    assert not any(raw[2*sep:2*other])
    changes = []
    for beat, (s, t) in enumerate(zip(boundaries, boundaries[1:]), 1):
        if raw[2*s:2*t] != raw[2*(other+s):2*(other+t)]:
            changes.append(beat)
    assert changes == [1, 2, 6]
    print("PCM 32 kHz, 16-bit; A/B changed only beats 1,2,6; one silent beat between takes")


def run_checks(directory):
    score = json.loads(START.read_text())
    take = directory / "take.json"
    assert "K→M→T→K" in run("pairs", START, "--pair", 1, 3)
    run("trade", START, 1, 3, "K", take)
    assert take.read_bytes() == VARIANT.read_bytes()
    new = [row[:] for row in score["matrix"]]
    for beat in (1, 2, 6):
        c = beat - 1
        new[0][c], new[2][c] = new[2][c], new[0][c]
    for matrix in (score["matrix"], new):
        assert all(sorted(row) == sorted(score["palette"]) for row in matrix + list(zip(*matrix)))
    midi_path = directory / "v.mid"
    for rev, ref, matrix in [(1, "variation.mid", new), (0, "original.mid", score["matrix"])]:
        run("render", take, midi_path, "--at", rev)
        verify_midi(midi_path, score, matrix)
        assert midi_path.read_bytes() == (EX / ref).read_bytes()
        midi_path.unlink()
    print("MIDI 1, 6 parts + conductor; decoded 72 note-on/off pairs across the two takes")
    ab = directory / "ab.wav"
    run("render", take, ab, "--compare", 0, "--solo", 1, 3)
    verify_pcm(ab)
    assert ab.read_bytes() == (EX / "duet-ab.wav").read_bytes()
    twins = json.loads(START.read_text())
    twins["voices"][2] = dict(twins["voices"][0], name="Twin")
    twin_start, twin_edit = directory / "twins.json", directory / "twin-edit.json"
    twin_start.write_text(json.dumps(twins))
    run("trade", twin_start, 1, 3, "K", twin_edit)
    for label, parts, base, expected in [
            ("mask", [1, 3], 0, "--solo 1 or --solo 3"),
            ("steady", [2], 0, "selected voice lines are unchanged"),
            ("same", [1], 1, "both takes use revision 1")]:
        msg = run("render", twin_edit, directory / f"{label}.wav", "--compare", base, "--solo", *parts)
        assert expected in msg, msg
    msg = run("render", twin_edit, directory / "alone.wav", "--compare", 0, "--solo", 1)
    assert "samples are identical" not in msg, msg
    print("A/B diagnostic: masked pair, unchanged selection, same revision, and audible solo distinguished")
    twice = directory / "twice.json"
    run("trade", take, 1, 3, "T", twice)
    assert run("show", twice).splitlines()[1:] == run("show", START).splitlines()[1:]
    branched = directory / "branch.json"
    run("rewind", twice, 1, branched)
    assert take.read_bytes() == branched.read_bytes()
    run("trade", START, 1, 2, "K", directory / "invalid", ok=False)
    assert not (directory / "invalid").exists()
    run("trade", take, 1, 3, "T", branched, ok=False)
    assert branched.read_bytes() == take.read_bytes()
    changed = json.loads(take.read_text())
    changed["moves"][0]["beats"] = [1]
    broken = directory / "broken.json"
    broken.write_text(json.dumps(changed))
    assert "disagrees" in run("show", broken, "--at", 0, ok=False)
    print("Exact inverse, multi-revision branch, whole-cycle exclusion, no clobber, and forged trace checked")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        run_checks(Path(temp))
