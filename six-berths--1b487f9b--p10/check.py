"""Verify distributed PCM, synchronized events, contrasts and score-input traps."""
from pathlib import Path
import csv
import tempfile
import wave

import numpy as np
from scipy.signal import butter, sosfiltfilt
from render import ROOT, RATE, N, HZ, read_score


def read_track(name):
    with wave.open(str(ROOT/"album"/(name+".wav"))) as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes()) == (2,2,RATE,N)
        pcm = np.frombuffer(w.readframes(N),dtype="<i2").reshape(-1,2) / 32768
    peak=20*np.log10(np.max(np.abs(pcm)))
    print(name, "peak dBFS",round(peak,3),"end 200ms max", np.max(np.abs(pcm[-RATE//5:])))
    assert -10 < peak < -1
    return pcm


def tone_rms(track, freq, lo, hi):
    sos=butter(3,[freq-12,freq+12],fs=RATE,btype="bandpass",output="sos")
    # Apply guard intervals around the integration slice to avoid filter edge bias.
    data=track[round((lo-.4)*RATE):round((hi+.4)*RATE)].mean(axis=1)
    inside=sosfiltfilt(sos,data)[round(.4*RATE):-round(.4*RATE)]
    return np.sqrt(np.mean(inside*inside))


def compare(actual, free, idx, lo, hi):
    a=tone_rms(actual,HZ[idx-1],lo,hi)
    b=tone_rms(free,HZ[idx-1],lo,hi)
    db=20*np.log10(a/b)
    print(f"{lo:.2f}–{hi:.2f}s tongue {idx}: {db:+.2f} dB")
    return db


if __name__=="__main__":
    score=ROOT/"music/score.txt"
    events=read_score(score)
    rows=list(csv.DictReader((ROOT/"album/events.csv").open()))
    assert len(events)==len(rows)
    for row, e in zip(rows,events):
        assert {k:type(v)(row[k]) for k,v in e.items()}==e
    a,b=read_track("six-berths"),read_track("open-tongues")
    assert np.array_equal(a[:round(15.2*RATE)], b[:round(15.2*RATE)])
    for idx,lo,hi in [(1,15.54,15.87),(1,20.74,20.98),(6,40.74,41.04)]:
        assert compare(a,b,idx,lo,hi)<-24
    assert abs(compare(a,b,5,15.54,15.87))<.5
    assert np.max(np.abs(a[-RATE//5:]))<.0002
    source=score.read_text()
    for src,rep in [('x1 .\nR . . . 4','x1 2\nR . . . 4'),('o1 . 3','o2 . 3'),('1> . . .','7 . . .')]:
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'score.txt'
            p.write_text(source.replace(src,rep,1))
            try: read_score(p)
            except ValueError as ex: print("rejected:",ex)
            else: raise AssertionError(rep)
    print("events, common prefix, active damping, neighbour, tail, invalid scores: ok")
