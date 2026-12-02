"""Run with the frozen P15 project directory as cwd, Python 3.10+."""
from fractions import Fraction
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import array
import subprocess
import sys
import wave
import importlib.util

spec = importlib.util.spec_from_file_location("reviewed_meter", Path("lantern_meter.py"))
lm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lm)


def exhaustive(tokens, slots):
    valid = []
    for counts in product((1, 2, 0), repeat=len(slots)):
        if sum(counts) != len(tokens):
            continue
        penalty = 0
        pos = 0
        for ch, n in zip(slots, counts):
            group = tokens[pos:pos+n]
            pos += n
            if not group:
                penalty += {"S": 3, "w": 2, ".": 0}[ch]
            elif group == ("|",):
                penalty += {"S": 3, "w": 1, ".": 0}[ch]
            elif "|" in group or ch == ".":
                break
            else:
                penalty += 6 * (group[0][0] != ("+" if ch == "S" else "-"))
                if n == 2:
                    penalty += 3 + 6 * group[-1].startswith("+")
        else:
            valid.append((penalty, counts))
    return min(valid, key=lambda x:x[0]) if valid else None


total = 0
for grid in ("S", ".", "wS", "S.w", ".Sw", "wwS"):
    for length in range(1, min(5, 2*len(grid)) + 1):
        for tokens in product(("+a", "-b", "|"), repeat=length):
            expect = exhaustive(tokens, grid)
            try:
                slots, cost = lm.arrange(tokens, grid)
            except ValueError:
                assert expect is None
            else:
                assert expect == (cost, tuple(map(len, slots)))
                assert tuple(v for g in slots for v in g) == tokens
            total += 1
print("complete grid/token comparisons", total)

song = "@title Signal at the Gate\n@bpm 113\n@meter Sw.\n+turn -the -key |\n@bpm 79\n@meter wS\n-now +speak -soft\n@bpm 300\n@meter .S\n| +go\n"
with TemporaryDirectory() as t:
    tmp = Path(t)
    proc = subprocess.run([sys.executable, 'lantern_meter.py', '-', '--score', str(tmp/'out.txt'),
                           '--wav', str(tmp/'out.wav')],input=song,text=True,capture_output=True)
    assert proc.returncode == 0, proc.stderr
    with wave.open(str(tmp/'out.wav'), 'rb') as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        samples = array.array('h', w.readframes(w.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    at = Fraction(0)
    for bpm, beats in ((113, ("+", "--", ".")), (79, ("-", "+-")), (300, (".", "+"))):
        for beat in beats:
            for char in beat:
                start = round(at*16000)
                at += Fraction(60, bpm * len(beat))
                end = round(at*16000)
                seg = samples[start:end]
                peak = max(map(abs, seg))
                assert peak == 0 if char == "." else (peak > 12000 if char == "+" else 1000 < peak < 10000)
                assert not any(seg[640:])
                if char != ".":
                    assert seg[0] == 0 and seg[1] != 0
                print(char,start,end,peak)
    assert len(samples) == round(at*16000)
    proc = subprocess.run([sys.executable, 'lantern_meter.py', '-'],input='\ufeff'+song,
                          text=True,capture_output=True)
    print("BOM input", proc.returncode, proc.stderr.strip())
