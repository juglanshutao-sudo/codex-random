"""End-to-end checks using new processes, a standalone MIDI reader, and decoded PCM."""
from array import array
import csv
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parent


def run(cwd, *args, ok=True):
    result = subprocess.run([sys.executable, str(ROOT / "clickmap.py"), *args], cwd=cwd,
                            capture_output=True, text=True)
    assert (result.returncode == 0) == ok, (args, result.stdout, result.stderr)
    return result.stdout if ok else result.stderr


def read_midi(path):
    data = path.read_bytes()
    assert data[:14] == bytes.fromhex("4d546864000000060000000101e0")
    assert data[14:18] == b"MTrk" and len(data) == 22 + int.from_bytes(data[18:22], "big")
    pos, tick, time, tempo = 22, 0, Fraction(0), 500000
    notes, meta, active = [], [], set()

    def var():
        nonlocal pos
        value = 0
        while True:
            byte = data[pos]
            pos += 1
            value = value * 128 + (byte & 127)
            if byte < 128:
                return value

    while pos < len(data):
        delta = var()
        tick += delta
        time += Fraction(delta * tempo, 480_000_000)
        kind = data[pos]
        pos += 1
        if kind == 255:
            tag = data[pos]
            pos += 1
            size = var()
            payload = data[pos:pos+size]
            pos += size
            meta.append((tick, tag, payload))
            if tag == 81:
                tempo = int.from_bytes(payload, "big")
        else:
            assert kind in (0x89, 0x99)
            note, velocity = data[pos:pos+2]
            pos += 2
            if kind == 0x99 and velocity:
                assert note not in active
                active.add(note)
                notes.append((time, note))
            else:
                active.remove(note)
    assert not active and meta[-1][1:] == (47, b"")
    return notes, meta, time


def check_audio(folder):
    notes, meta, duration = read_midi(folder / "click.mid")
    with wave.open(str(folder / "click.wav")) as stream:
        assert (stream.getnchannels(), stream.getsampwidth()) == (1, 2)
        rate, count = stream.getframerate(), stream.getnframes()
        pcm = array("h", stream.readframes(count))
        if sys.byteorder != "little":
            pcm.byteswap()
    starts = []
    silence = rate
    for i, sample in enumerate(pcm):
        if abs(sample) > 50:
            if silence > rate // 200:
                starts.append(i)
            silence = 0
        else:
            silence += 1
    assert len(starts) == len(notes)
    worst = max(abs(frame - sec * rate) for frame, (sec, _) in zip(starts, notes))
    assert worst <= Fraction(1, 2) and abs(count-duration*rate) <= Fraction(1, 2)
    return notes, meta, duration, float(worst)


def check():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        run(d, "new", "blank.json", "--title", "Rehearsal", "--count-in", "1")
        run(d, "add", "blank.json", "a.json", "--name", "A", "--bars", "2", "--bpm", "120")
        run(d, "add", "a.json", "b.json", "--name", "B", "--meter", "7/8", "--groups", "2+2+3",
            "--bars", "1", "--bpm", "90", "--density", "groups")
        unchanged = (d / "b.json").read_bytes()
        run(d, "set", "b.json", "bad.json", "2", "--groups", "3+3", ok=False)
        assert not (d / "bad.json").exists()
        run(d, "set", "b.json", "b.json", "1", "--bpm", "130", ok=False)
        assert (d / "b.json").read_bytes() == unchanged
        assert "7/8" in run(d, "show", "b.json")
        run(d, "render", "b.json", "master")
        run(d, "render", "b.json", "master", ok=False)
        notes, meta, duration, error = check_audio(d/"master")
        assert len(notes) == 15 and notes[12][0] == 6
        assert [n for _, n in notes[12:]] == [76, 77, 77]
        assert (5760, 88, bytes((7, 3, 12, 8))) in meta
        assert (5760, 81, bytes.fromhex("0a2c2b")) in meta
        assert abs(duration - Fraction(25, 3)) < Fraction(1, 100000)
        with (d/"master"/"cues.csv").open() as f:
            rows = list(csv.DictReader(f))
        assert [int(r["start_frame"]) for r in rows] == [0, 96000, 288000]
        run(d, "set", "b.json", "edited.json", "1", "--bpm", "150")
        run(d, "render", "edited.json", "faster")
        assert check_audio(d/"faster")[0][12][0] == Fraction(24, 5)
        listed = run(d, "show", "b.json")
        index = next(line.split()[0] for line in listed.splitlines() if "7/8" in line)
        assert index == "2" and any("pre" in line and "Count-in" in line for line in listed.splitlines())
        run(d, "extract", "b.json", "loop.json", index, index, "--repeat", "3", "--count-in", "1")
        run(d, "render", "loop.json", "loop", "--rate", "44100")
        loop_notes, _, loop_duration, loop_error = check_audio(d/"loop")
        assert len(loop_notes) == 7+3*3 and abs(loop_duration - Fraction(28,3)) < Fraction(1,100000)
        assert (d/"b.json").read_bytes() == unchanged
        run(d, "extract", "b.json", "wrong-order.json", "2", "1", ok=False)
        run(d, "extract", "b.json", "too-many.json", "1", "2", "--repeat", "200", ok=False)
        print(f"PASS: 7/8 extract, three passes and one lead-in; {len(loop_notes)} clicks; drift {loop_error:.3f} samples.")
        run(d, "move", "edited.json", "moved.json", "2", "1")
        run(d, "remove", "moved.json", "one.json", "2")
        run(d, "settings", "one.json", "no-count.json", "--count-in", "0")
        run(d, "render", "no-count.json", "sparse", "--rate", "44100")
        assert len(check_audio(d/"sparse")[0]) == 3
        assert (d/"b.json").read_bytes() == unchanged
        print(f"PASS: draft/edit/reopen/reorder/remove/count-in; 15 impulses, maximum offset {error:.3f} samples.")
        run(d, "render", str(ROOT/"examples"/"night-shift.json"), "example")
        notes, _, duration, error = check_audio(d/"example")
        print(f"PASS: original example, {len(notes)} clicks, {float(duration):.6f} s, offset {error:.3f} samples.")

        run(d, "render", str(ROOT/"examples"/"pathetique-cello.json"), "audition")
        notes, _, duration, error = check_audio(d/"audition")
        assert len(notes) == 61
        assert notes[45][0] == Fraction(225,8) and notes[46][0]-notes[45][0] == Fraction(833334,1_000_000)
        print(f"PASS: Tchaikovsky cello practice, {len(notes)} clicks, {float(duration):.6f} s, offset {error:.3f} samples.")


if __name__ == "__main__":
    check()
