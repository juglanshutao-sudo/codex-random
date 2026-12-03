"""Capture an actual ffplay run of the master and controls, checking all PCM frames.

The SDL disk backend enables verification on a computer without speakers.
Running this script takes the playback duration. Keep captures in a temp directory.
"""
import hashlib
import json
import os
import subprocess
import tempfile
import wave
from pathlib import Path


def pcm(path):
    with wave.open(str(path), "rb") as source:
        return source.readframes(source.getnframes())


def compare(source, capture):
    expected = pcm(source)
    played = capture.read_bytes()
    offset = played.find(expected)
    assert offset >= 0, "Complete source PCM missing from playback device"
    return {"source_pcm_bytes": len(expected), "capture_bytes": len(played),
            "source_offset_bytes": offset, "source_pcm_sha256": hashlib.sha256(expected).hexdigest(),
            "capture_sha256": hashlib.sha256(played).hexdigest()}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    audio = root / "audio"
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)
        control_path = path / "controls.wav"
        with wave.open(str(control_path), "wb") as target:
            target.setparams((2, 2, 32000, 0, "NONE", ""))
            for name in ("A-dry", "B-passage", "C-vacancy"):
                target.writeframes(pcm(audio / (name + ".wav")))
        result = {}
        for label, source in [("master", audio / "three-doors.wav"), ("controls", control_path)]:
            capture = path / (label + ".raw")
            env = dict(os.environ, SDL_AUDIODRIVER="disk", SDL_DISKAUDIOFILE=str(capture))
            subprocess.run(["ffplay", "-nodisp", "-autoexit", "-loglevel", "error", str(source)],
                           env=env, check=True)
            result[label] = compare(source, capture)
        print(json.dumps(result, indent=2))
