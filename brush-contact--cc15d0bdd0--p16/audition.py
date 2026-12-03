"""Play a performance with ffplay, optionally checking the PCM delivered by SDL."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
import wave
from pathlib import Path


def audition(wav, capture):
    with wave.open(str(wav), "rb") as source:
        rate, frames = source.getframerate(), source.getnframes()
        pcm = source.readframes(frames)
    command = ["ffplay", "-autoexit", "-nodisp", "-loglevel", "error", str(wav)]
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "device.pcm"
        env = os.environ.copy()
        if capture:
            env.update(SDL_AUDIODRIVER="disk", SDL_DISKAUDIOFILE=str(raw))
        start = time.monotonic()
        completed = subprocess.run(command, env=env, capture_output=True, text=True)
        if completed.returncode or "Failed to open file" in completed.stderr or "failed to open audio" in completed.stderr.lower():
            raise RuntimeError(completed.stderr.strip() or "ffplay failed")
        report = {"file": wav.name, "duration_s":round(frames/rate,4),
                  "elapsed_s":round(time.monotonic()-start,3), "frames":frames,
                  "pcm_sha256":hashlib.sha256(pcm).hexdigest()}
        if capture:
            output = raw.read_bytes()
            offset = output.find(pcm)
            if offset == -1:
                raise RuntimeError("SDL device capture did not contain the complete original PCM")
            report.update(driver="SDL disk", capture_bytes=len(output), pcm_offset_bytes=offset,
                          complete_pcm_reached_output=True)
        else:
            report["driver"] = "system default"
        print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("wav",type=Path)
    cli.add_argument("--capture",action="store_true",help="run real-time disk output for a headless machine")
    args = cli.parse_args()
    try:
        audition(args.wav,args.capture)
    except (OSError, RuntimeError, wave.Error) as exc:
        cli.exit(2,f"audition: {exc}\n")
