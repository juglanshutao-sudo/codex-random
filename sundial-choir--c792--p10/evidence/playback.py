"""Run a full ffplay session using SDL's monitored audio output and check its PCM."""
from pathlib import Path
import subprocess
import os
import sys
import tempfile
import time
import wave
import numpy as np

source = Path(sys.argv[1])
with wave.open(str(source)) as w:
    assert w.getsampwidth() == 2 and w.getnchannels() == 2
    rate = w.getframerate()
    reference = w.readframes(w.getnframes())
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
    sink = Path(tmp).resolve() / "device.raw"
    # ffplay may close its device with the final callback still queued. Give that
    # callback a half-second transport post-roll without changing the master.
    transport = sink.with_suffix(".wav")
    with wave.open(str(transport), "wb") as padded:
        padded.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        padded.writeframes(reference + bytes(4 * (rate//2)))
    env = dict(os.environ, SDL_AUDIODRIVER="disk", SDL_DISKAUDIOFILE=str(sink))
    cmd = ["ffplay", "-hide_banner", "-nostats", "-loglevel", "info",
           "-nodisp", "-autoexit", str(transport)]
    start = time.monotonic()
    finished = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
    print(finished.stderr.replace(str(sink), "device.raw").strip())
    finished.check_returncode()
    actual = sink.read_bytes()
    print(f"elapsed {time.monotonic()-start:.2f}s; device delivered {len(actual)//4} frames at {rate} Hz")
    match = actual.find(reference)
    if match < 0:
        for sec in [1, 10, 20, 35]:
            pos = sec*rate*4
            print(f"marker at {sec}s found at byte {actual.find(reference[pos:pos+400])}")
        raise SystemExit("SDL output did not contain the full stereo PCM master")
    assert match % 4 == 0
    print(f"complete master matches byte-for-byte from callback frame {match//4}; "
          f"nonzero stereo samples={np.count_nonzero(np.frombuffer(reference,dtype='<i2'))}")
