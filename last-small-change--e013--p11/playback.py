"""Exercise the actual SDL playback path and compare its stereo bytes to FLAC decode."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np


def playback(path):
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        captured = Path(directory) / "card.raw"
        environment = dict(os.environ, SDL_AUDIODRIVER="disk", SDL_DISKAUDIOFILE=str(captured),
                           SDL_DISKAUDIODELAY="1")
        run = subprocess.run(["ffplay", "-v", "warning", "-nostats", "-nodisp", "-autoexit", str(path)],
                             env=environment, capture_output=True, timeout=70, check=True)
        pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-"])
        expected = np.frombuffer(pcm, "<i2").reshape(-1,2)
        actual = np.fromfile(captured, "<i2").reshape(-1,2)
        def active_range(signal):
            active = np.flatnonzero(np.any(signal != 0, axis=1))
            return int(active[0]), int(active[-1] + 1)
        start, end = active_range(expected)
        left, right = active_range(actual)
        assert np.array_equal(expected[start:end], actual[left:right]), "SDL output differs from decoded sound"
        return {"player":"FFplay / SDL disk audio device","player_exit_code":run.returncode,
                "source_frames":len(expected),"output_frames":len(actual),
                "matching_first_to_last_active_frames":end-start,
                "output_active_pcm_sha256":hashlib.sha256(actual[left:right].tobytes()).hexdigest(),
                "mode":"software loopback; no speaker or human listening"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path, nargs="?", default=Path("audio/last-small-change.flac"))
    print(json.dumps(playback(cli.parse_args().path), indent=2))
