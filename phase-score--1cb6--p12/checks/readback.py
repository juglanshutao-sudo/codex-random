"""Audit the shipped bundle with the JDK's MIDI parser and independent WAV reader."""
import csv
from collections import Counter
from fractions import Fraction
from pathlib import Path
import subprocess
import wave
import numpy as np

root=Path(__file__).resolve().parents[1]
out=root/"evidence"/"tideline"
decoded=subprocess.check_output(["java",str(root/"checks"/"MidiRead.java"),str(out/"score.mid")],text=True)
lines=decoded.splitlines()
assert lines[:2] == ["format=1 ppq=480 tracks=5 ticks=9600", "tempo_us=535714"]
with (out/"events.csv").open(encoding="utf-8") as fh:
    expected=Counter(tuple(row) for row in list(csv.reader(fh))[1:])
actual=Counter(tuple(line.split("\t")) for line in lines[2:])
assert actual==expected and sum(actual.values())==56
with wave.open(str(out/"audition.wav"),"rb") as w:
    assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(2,2,32000)
    frames=w.getnframes()
    assert frames==round(Fraction(535714*20*32000,1_000_000))
    x=np.frombuffer(w.readframes(frames),dtype="<i2").reshape(-1,2).astype(float)/32768
print(f"{lines[0]}, tempo={lines[1]}, exact CSV/MIDI matches={sum(expected.values())}")
print(f"PCM frames={frames}, channels=2, sample rate=32000, peak={np.max(np.abs(x)):.5f}, "
      f"RMS dBFS={20*np.log10(np.sqrt(np.mean(x*x,axis=0)))}")
