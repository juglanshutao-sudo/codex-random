"""Build two original click tracks, read the onsets, then exercise release QA."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[1]
RATE = 8000

# Independent hand-authored edit sheet. Points tagged "detail" are edit
# boundaries logged in the revised assembly. "listen" points stay held out.
EVENTS = [
    ("initial", "head", 0, 1000),
    ("listen", "gate latch", 1100, 2372),
    ("listen", "radio click", 2300, 3879),
    ("listen", "chain tap", 3400, 5258),
    ("listen", "meter tick", 4700, 6873),
    ("initial", "slow section ends", 6000, 8500),
    ("listen", "rope snap", 7100, 9600),
    ("listen", "bell", 9000, 11500),
    ("detail", "speed ramp begins", 10000, 12500),
    ("detail", "speed ramp turns", 11000, 13870),
    ("listen", "stern wash", 11300, 14060),
    ("initial", "tail", 12000, 14500),
]


def make_wave(times):
    signal = bytearray((max(times) + 40) * 8 * 2)
    for ms in times:
        for i in range(48):
            amplitude = 18000 if (i // 4) % 2 == 0 else -18000
            struct.pack_into("<h", signal, (ms*8 + i)*2, amplitude)
    encoded = io.BytesIO()
    with wave.open(encoded, "wb") as track:
        track.setparams((1, 2, RATE, 0, "NONE", "PCM"))
        track.writeframes(signal)
    return encoded.getvalue()


def onsets(data):
    with wave.open(io.BytesIO(data), "rb") as track:
        samples = struct.iter_unpack("<h", track.readframes(track.getnframes()))
        active = False
        result = []
        for index, (sample,) in enumerate(samples):
            now = abs(sample) > 10000
            if now and not active:
                result.append(index * 1000 // track.getframerate())
            active = now
    return result


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio-dir", type=Path, help="also save the two synthetic WAV files in a new directory")
    args = parser.parse_args()
    audio = [make_wave([row[column] for row in EVENTS]) for column in (2,3)]
    if args.audio_dir:
        args.audio_dir.mkdir()
        for name, data in zip(("assembly.wav", "release.wav"), audio):
            (args.audio_dir / name).write_bytes(data)
    old, new = map(onsets, audio)
    measured = [(a,b,row[0],row[1]) for a,b,row in zip(old,new,EVENTS,strict=True)]
    obs = [[str(a),str(b),label] for a,b,role,label in measured if role == "listen"]
    with (ROOT/"examples/observations.csv").open(newline="") as f:
        assert list(csv.reader(f))[1:] == obs
    for name, roles in [("landmarks.csv", {"initial"}), ("landmarks-final.csv", {"initial","detail"})]:
        with (ROOT/"examples"/name).open(newline="") as f:
            assert list(csv.reader(f))[1:] == [[str(a), str(b)] for a,b,role,_ in measured if role in roles]
    runs = []
    with tempfile.TemporaryDirectory() as d:
        delivery = Path(d)/"release.vtt"
        expected = (ROOT/"evidence/river-release.vtt").read_bytes()
        delivery.write_bytes(expected)
        for landmarks, code in [("landmarks.csv",3), ("landmarks-final.csv",0)]:
            before = delivery.read_bytes()
            proc = subprocess.run([sys.executable,"retime.py","apply","examples/river.vtt",
                "examples/"+landmarks, str(delivery),"--replace","--observations","examples/observations.csv",
                "--max-error-ms","20","--json"], cwd=ROOT, capture_output=True, text=True, check=False)
            assert proc.returncode == code, proc.stderr
            audit = json.loads(proc.stdout)["observations"]
            after = delivery.read_bytes()
            assert (after == before) == (code == 3)
            assert audit["max_absolute_ms"] == (260 if code == 3 else 8)
            runs.append(dict(landmarks=landmarks, exit_code=code, max_abs_ms=audit["max_absolute_ms"],
                             median_abs_ms=audit["median_absolute_ms"],
                             before_sha256=hashlib.sha256(before).hexdigest(),
                             after_sha256=hashlib.sha256(after).hexdigest()))
        assert delivery.read_bytes() == (ROOT/"evidence/river-final.vtt").read_bytes()
    print(json.dumps(dict(sample_rate_hz=RATE, wav_sha256=[hashlib.sha256(x).hexdigest() for x in audio],
                          role_order="source_ms observed_ms role label", measured=measured, exports=runs), indent=2))


if __name__ == "__main__":
    run()
