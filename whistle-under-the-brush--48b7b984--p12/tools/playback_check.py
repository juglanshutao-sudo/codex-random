"""Exercise ffplay's audio clock and SDL output; compare captured PCM to decode."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def check(path):
    reference = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),
                                         "-f","s16le","-acodec","pcm_s16le","-"])
    expected = np.frombuffer(reference, "<i2")
    with tempfile.TemporaryDirectory(prefix="brush-audio-") as folder:
        dest = Path(folder) / 'stream.pcm'
        env = dict(os.environ, SDL_AUDIODRIVER="disk", SDL_DISKAUDIOFILE=str(dest))
        command = ["ffplay", "-hide_banner","-nostats","-loglevel","warning",
                   "-nodisp","-autoexit", str(path)]
        start = time.monotonic()
        result = subprocess.run(command, env=env, capture_output=True, timeout=50, check=True)
        elapsed = time.monotonic() - start
        actual = np.fromfile(dest, "<i2")
        first_expected, first_actual = np.flatnonzero(expected)[0], np.flatnonzero(actual)[0]
        offset = int(first_actual-first_expected)
        assert offset >= 0
        length = min(len(expected), len(actual)-offset)
        delta = expected[:length] != actual[offset:offset+length]
        assert not delta.any() and not expected[length:].any()
        assert not actual[:offset].any() and not actual[offset+length:].any()
        return {"file":str(path.relative_to(ROOT)), "exit":result.returncode,
                "elapsed_s":round(elapsed,2),"source_samples":len(expected),
                "captured_samples":len(actual), "unbuffered_compared_samples":length,
                "leading_latency_samples":offset,"differing_audio_samples":int(delta.sum())}


if __name__ == '__main__':
    tracks = sorted(p for p in (ROOT/"audio").rglob("*") if p.is_file())
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(tracks)) as pool:
        rows = list(pool.map(check, tracks))
    print(json.dumps({"player":"ffplay with SDL disk audio output","physical_sink":False,
                      "listeners":0, "tracks":rows}, indent=2))
