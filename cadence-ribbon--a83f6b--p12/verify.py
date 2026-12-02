"""Independently check a Cadence Ribbon take against a retained receipt."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import wave


FILES = ("audio.wav", "beats.csv", "score.json")
RATE = 44100
COLUMNS = ("frame", "seconds", "beat", "part", "instrument", "midi", "drift_beats",
           "duration_s", "gain", "pan", "brightness")


def require(truth, message):
    if not truth:
        raise ValueError(message)


def verify(folder, receipt):
    expected = json.loads(receipt.read_text())
    require(expected["format"] == "cadence-take/1", "unknown receipt format")
    hashes = expected["sha256"]
    require(isinstance(hashes, dict) and set(hashes) == set(FILES), "receipt requires three files")
    for name in FILES:
        actual = hashlib.sha256((folder / name).read_bytes()).hexdigest()
        require(actual == hashes[name], f"{name}: SHA-256 does not match receipt")
    m = json.loads((folder / "score.json").read_text())
    require(m["version"] in (1, 2), "unknown score version")
    require(m["movement"] in ("bobbin", "undertow", "afterlight"), "unknown movement")
    require(type(m["seed"]) is int and 0 <= m["seed"] < 2**32, "invalid seed")
    duration, tail, n = m["clock_seconds"], m["tail_seconds"], m["beats"]
    require(12 <= duration <= 60 and 0 < tail <= 4 and type(n) is int and n > 0,
            "invalid clock length, release or beat count")
    require(m["sample_rate"] == RATE, "unsupported sample rate")
    require(math.isfinite(m["master_gain"]) and m["master_gain"] > 0, "invalid master gain")
    with wave.open(str(folder / "audio.wav")) as wav:
        require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getcomptype())
                == (RATE, 2, 2, "NONE"), "WAV must be 44.1 kHz stereo PCM16")
        count = wav.getnframes()
        require(count == m["frames"] == round(RATE * (duration+tail)), "WAV frame count")
        raw = wav.readframes(count)
        require(len(raw) == 4 * count, "truncated WAV")
        require(hashlib.sha256(raw).hexdigest() == m["pcm_sha256"], "manifest PCM SHA-256")
    parts = {p["name"]: p for p in m["parts"]}
    require(len(parts) == len(m["parts"]) == 3, "expected three distinct parts")
    for p in parts.values():
        require(n > abs(p["drift"])*math.pi, "non-monotonic part clock")
    last_beat = dict.fromkeys(parts, -1)
    with (folder / "beats.csv").open(newline="") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == COLUMNS, "incorrect ledger columns")
        total = 0
        previous_frame = -1
        for total, row in enumerate(reader, 1):
            label = f"beats.csv row {total+1}"
            require(set(row) == set(COLUMNS), f"{label}: unexpected column")
            name = row["part"]
            require(name in parts, f"{label}: unknown part")
            part = parts[name]
            require(row["instrument"] == part["instrument"] and float(row["drift_beats"]) == part["drift"],
                    f"{label}: instrument or drift disagrees with score")
            beat, frame = int(row["beat"]), int(row["frame"])
            require(0 <= beat <= n and beat > last_beat[name], f"{label}: invalid beat sequence")
            require(last_beat[name] >= 0 or beat == 0, f"{label}: missing opening")
            require(frame >= previous_frame and 0 <= frame < count, f"{label}: out-of-order frame")
            require(abs(frame / RATE - float(row["seconds"])) <= 5.01e-8, f"{label}: seconds vs frame")
            last_beat[name], previous_frame = beat, frame
            # Test a recorded frame by projecting its half-sample boundaries forwards.
            # This uses no renderer, event scheduler, floating-point bisection or NumPy.
            def phase(x):
                return n*x + part["drift"]*math.sin(math.pi*x)**2
            u, half = frame/(RATE*duration), .50001/(RATE*duration)
            require(phase(u-half) <= beat <= phase(u+half), f"{label}: phase crossing outside frame")
            length = float(row["duration_s"])
            require(0 < length <= 4 and frame + round(RATE*length) <= count, f"{label}: note duration")
            require(0 <= int(row["midi"]) <= 127 and -1 <= float(row["pan"]) <= 1,
                    f"{label}: MIDI pitch or pan")
            require(0 < float(row["gain"]) <= 2 and 0 < float(row["brightness"]) <= 2,
                    f"{label}: invalid gain or brightness")
    require(total == m["attacks"], "manifest attack count disagrees with ledger")
    require(set(last_beat.values()) == {n}, "missing final cadence")
    return dict(movement=m["movement"], attacks=total, frames=count, reunion_frame=round(duration*RATE),
                sha256=hashes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("take", type=Path)
    parser.add_argument("--receipt", type=Path, help="independently retained receipt (default: take/receipt.json)")
    args = parser.parse_args()
    try:
        report = verify(args.take, args.receipt or args.take / "receipt.json")
    except (OSError, ValueError, TypeError, KeyError, EOFError, csv.Error, wave.Error) as exc:
        parser.exit(1, f"verification failed: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
