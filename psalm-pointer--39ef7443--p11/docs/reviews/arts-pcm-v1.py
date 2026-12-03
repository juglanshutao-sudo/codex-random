"""Independent check of audible note heads against GABC. Takes exported directories."""
from pathlib import Path
import re
import sys
import wave
import numpy as np


def inspect(folder):
    gabc = (folder / "score.gabc").read_text().split("(c4)")[1]
    halves = gabc.partition("(;)")
    assert halves[1] and len(halves[0].split()) > 0 and gabc.strip().endswith("(::)")
    decode = lambda s: re.findall(r"([^\s()]+)\(([a-m]+)\)",s)
    left, right = decode(halves[0]), decode(halves[2])
    groups = left + right
    with wave.open(str(folder/"practice.wav")) as f:
        sr = f.getframerate()
        assert f.getsampwidth()==2 and f.getnchannels()==1
        pcm = np.frombuffer(f.readframes(f.getnframes()),dtype="<i2")
    # Find syllable boundaries in PCM by long silent runs, independent of tempo.
    nz = np.flatnonzero(pcm)
    breaks = np.flatnonzero(np.diff(nz) > .025*sr)
    beginnings = np.r_[nz[0], nz[breaks+1]]
    ends = np.r_[nz[breaks]+1, nz[-1]+1]
    assert len(groups) == len(beginnings)
    gaps = (beginnings[1:]-ends[:-1])/sr
    assert int(np.argmax(gaps)) == len(left)-1
    print(folder.name, "sample rate",sr,"duration",len(pcm)/sr,
          "syllables",len(groups),"between-halves silence",round(max(gaps),4))
    # C4 clef places j at C5. Pitch classes follow the diatonic scale.
    letters = "abcdefghijklm"
    semitones = [-15,-13,-12,-10,-8,-7,-5,-3,-1,0,2,4,5]
    errors = []
    for (lyric, notes), begin, end in zip(groups,beginnings,ends):
        for j, letter in enumerate(notes):
            pos = lambda t: int(begin + (end-begin)*(j+t)/len(notes))
            mid = pcm[pos(.15):pos(.85)]
            # A zero-padded FFT on the sustained central region; no source synthesis code.
            bins = 2**16
            spectrum = abs(np.fft.rfft(mid*np.hanning(len(mid)),n=bins))
            f0 = np.argmax(spectrum)*sr/bins
            ref = 523.2511306 * 2**(semitones[letters.index(letter)]/12)
            cents = 1200*np.log2(f0/ref)
            assert abs(cents)<3, (lyric,letter,f0,ref)
            errors.append(abs(cents))
            print(f"  {lyric:7} {letter} {f0:8.3f} Hz expected {ref:8.3f} Hz")
    print(len(errors),"notes, max cents",round(max(errors),3))


for name in sys.argv[1:]:
    inspect(Path(name))
