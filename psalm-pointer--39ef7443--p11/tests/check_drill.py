"""Independent waveform measurement for the documented 80%, -5 semitone echo drill."""
import csv
from pathlib import Path
import re
import sys
import wave

import numpy as np

source, drill = map(Path,sys.argv[1:3])
gabc = (source/"score.gabc").read_text().split("(;)")[1]
clusters = re.findall(r"([^\s()]+)\(([a-m]+)\)",gabc)
expected = [(idx,text,letter) for idx,(text,group) in enumerate(clusters,1) for letter in group]
with (drill/"cues.tsv").open() as f:
    cues = list(csv.DictReader(f,delimiter="\t"))
with wave.open(str(drill/"drill.wav")) as f:
    rate = f.getframerate()
    pcm = np.frombuffer(f.readframes(f.getnframes()),dtype="<i2")
assert rate==16000 and len(pcm)==int(cues[-1]["end_frame"])
for c in (1,2):
    cycle = [r for r in cues if int(r["cycle"])==c]
    notes = [r for r in cycle if r["event"]=="note"]
    assert [(int(r["syllable"]),r["text"],r["gabc"]) for r in notes]==expected
    for r in notes:
        start,end = int(r["start_frame"]),int(r["end_frame"])
        actual = pcm[start+(end-start)//6:end-(end-start)//6]
        bins = 2**17
        hz = np.argmax(abs(np.fft.rfft(actual*np.hanning(len(actual)),n=bins)))*rate/bins
        semitone = dict(zip("abcdefghijklm",[-15,-13,-12,-10,-8,-7,-5,-3,-1,0,2,4,5]))[r["gabc"]]
        expected_hz = 523.2511306*2**((semitone-5)/12)
        cents = 1200*np.log2(hz/expected_hz)
        assert abs(cents)<3
        print(f"cycle {c} | {r['text']} | {r['gabc']} | {hz:.3f} Hz | error {cents:+.3f} cent")
    spans = {r["event"]:(int(r["start_frame"]),int(r["end_frame"])) for r in cycle if r["event"]!="note"}
    start,end = spans["sing_alone"]
    assert not np.any(pcm[start:end])
    assert end-start==spans["breath"][0]-int(notes[0]["start_frame"])
    print(f"response silent for {(end-start)/rate:.5f} s, equal to the guide phrase")
print(f"Validated {2*len(expected)} guided notes and {len(pcm)/rate:.5f} s of audio.")
