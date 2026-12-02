"""Recreate the tiny original silent 8 kHz timing fixtures in this directory."""
from pathlib import Path
import wave

for name, frames in (("proof-A", 640), ("proof-B", 720), ("proof-short", 639)):
    path = Path(__file__).with_name(f"{name}.wav")
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 1, 8000, 0, "NONE", "PCM"))
        wav.writeframes(b"\x80" * frames)
