"""Play a full concert through FFplay and measure the actual SDL output."""
import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.signal import correlate
from verify import decode

ROOT = Path(__file__).resolve().parent

def measure(path, channels, expected):
    pcm = np.fromfile(path, dtype="<i2").reshape(-1, channels) / 32768.
    probe = expected[:96000,0]
    result = correlate(pcm[:112384,0], probe, mode="valid", method="fft")
    offset = int(np.argmax(result))
    if not (0 <= offset < 8192):
        raise ValueError(f"Unexpected FFplay leading latency {offset}")
    n = min(len(expected), len(pcm)-offset)
    output = pcm[offset:offset+n]
    target = np.asarray(expected[:n], dtype=float)
    agreement = np.vdot(output,target) / (np.linalg.norm(output)*np.linalg.norm(target))
    if n < len(expected)-1024 or agreement < .99 or np.max(np.abs(output)) >= 1:
        raise ValueError(f"Playback mismatch {n}/{len(expected)} {agreement}")
    return dict(channels=channels, written_frames=len(pcm), leading_frames=offset,
                matched_frames=n, correlation=round(float(agreement),7),
                peak=round(float(np.max(abs(output))),6))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--capture-dir", type=Path, help="reuse existing ffplay-stereo.pcm / ffplay-mono.pcm")
    ap.add_argument("--release", type=Path, default=ROOT/"release")
    ap.add_argument("--evidence", type=Path, default=ROOT/"evidence")
    args = ap.parse_args()
    concert = args.release/"concert.m4a"
    decoded = decode(concert,0,2)
    entries = {}
    with tempfile.TemporaryDirectory() as tmp:
        for mode,ch in (("stereo",2),("mono",1)):
            path=(args.capture_dir or Path(tmp))/f"ffplay-{mode}.pcm"
            if args.capture_dir is None:
                cmd=["ffplay","-nodisp","-nostats","-autoexit","-loglevel","error"]
                if ch==1:
                    cmd += ["-af","pan=mono|c0=0.5*c0+0.5*c1"]
                subprocess.run(cmd+[str(concert)],check=True,
                    env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(path)})
            target=decoded if ch==2 else decoded.mean(axis=1,keepdims=True)
            entries[mode]=measure(path,ch,target)
    (args.evidence/"playback.json").write_text(json.dumps(
        {"player":"FFplay; SDL disk audio output","source":"concert.m4a","runs":entries},indent=2)+"\n")
    print("Both complete FFplay renderings match the decoded concert.")

if __name__=="__main__":
    main()
