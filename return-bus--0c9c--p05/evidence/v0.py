"""Independent FFmpeg three-channel pulse experiment. Run in an empty directory."""
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    src, dst = [Path(tmp, p) for p in ("three.wav", "two.wav")]
    with wave.open(str(src), "wb") as w:
        w.setparams((3, 2, 48000, 0, "NONE", "PCM"))
        w.writeframes(struct.pack("<9h", 600, 0, 0, 0, 900, 0, 0, 0, 1200))
    executable = shutil.which("ffmpeg")
    if executable is None:
        raise SystemExit("This external baseline requires ffmpeg on PATH.")
    subprocess.run([executable, "-v", "error", "-i", str(src), "-af",
                    "pan=stereo|c0=c0+c2|c1=c0+c1", str(dst)], check=True)
    with wave.open(str(dst), "rb") as w:
        actual = list(struct.iter_unpack("<hh", w.readframes(w.getnframes())))
    assert actual == [(600, 600), (0, 900), (1200, 0)]
    print(actual)
