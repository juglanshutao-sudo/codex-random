"""Exercise ffplay, capture the SDL device output and locate the decoded WAV in it."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

wav = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]/"demo"/"lantern.wav"
with tempfile.TemporaryDirectory() as tmp:
    capture = Path(tmp)/"speaker.raw"
    env = dict(os.environ, SDL_AUDIODRIVER="disk", SDL_DISKAUDIOFILE=str(capture))
    subprocess.run(["ffplay","-hide_banner","-loglevel","error","-nostats","-nodisp","-autoexit",
                    str(wav)],env=env, check=True,timeout=30)
    with wave.open(str(wav)) as w:
        pcm = w.readframes(w.getnframes())
    raw = capture.read_bytes()
    offset = raw.find(pcm[:48000])
    if offset < 0:
        raise SystemExit("decoded WAV missing from SDL capture")
    prefix = min(len(raw)-offset,len(pcm))
    # End-of-stream autoexit may stop the SDL device during its final buffer.
    while prefix and raw[offset:offset+prefix] != pcm[:prefix]:
        prefix -= 512
    if prefix < len(pcm)*.95:
        raise SystemExit(f"only {prefix}/{len(pcm)} PCM bytes match")
    print(f"ffplay SDL disk playback: {prefix}/{len(pcm)} contiguous source PCM bytes verified; start offset {offset}.")
