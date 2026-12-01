"""Exercise ffplay's real-time audio path and compare SDL's device bytes to the master."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import wave


def compare(wav_path):
    with wave.open(str(wav_path), "rb") as src:
        count, sr = src.getnframes(), src.getframerate()
        width = src.getnchannels() * src.getsampwidth()
        master = src.readframes(count)
    with tempfile.TemporaryDirectory() as temp:
        raw = Path(temp) / "device.raw"
        env = {**os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(raw)}
        run = subprocess.run(["ffplay", "-autoexit", "-nodisp", "-nostats", "-hide_banner", str(wav_path)],
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             timeout=count / sr + 30)
        device = raw.read_bytes() if raw.exists() else b""
    position = device.find(master)
    return {"player": subprocess.check_output(["ffplay", "-version"], text=True).splitlines()[0],
            "device": "SDL disk output", "exit": run.returncode, "master_frames": count,
            "captured_frames": len(device) // width,
            "master_offset_frames": position // width if position >= 0 else None,
            "master_sha256_pcm": hashlib.sha256(master).hexdigest(),
            "pass": run.returncode == 0 and position >= 0 and position % width == 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wav", type=Path)
    result = compare(parser.parse_args().wav)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["pass"] else 1)
