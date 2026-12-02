"""Independent score replay, deterministic master and decoded delivery checks."""
import csv
import hashlib
import json
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy import signal
from measure_revision import measure
from render import encode, make
from score import compose

HERE = Path(__file__).resolve().parent
evidence = HERE / "evidence"
published = HERE / "listening" / "after-backspace.opus"
report = json.loads((evidence/"render.json").read_text())

def decode(path):
    data = subprocess.check_output(["ffmpeg","-loglevel","error","-i",str(path),"-acodec","pcm_f32le","-f","f32le","-"])
    return np.frombuffer(data,dtype="<f4").reshape(-1,2)

def replay():
    carriage = 0
    loaded = False
    row = 1
    sheets = defaultdict(lambda: [" "]*24)
    bells = []
    with (evidence/"events.csv").open() as f:
        events = list(csv.DictReader(f))
    for ev in events:
        assert int(ev["before"]) == carriage and int(ev["line"]) == row
        kind = ev["action"]
        if kind in ("key","space","back"):
            assert loaded
            if kind=="key":
                sheets[row][carriage] = ev["character"]
            carriage += -1 if kind=="back" else 1
        elif kind=="load":
            loaded = True
        elif kind=="lift":
            loaded = False
        elif kind=="return":
            carriage=0
            if loaded:
                row+=1
        elif kind=="bell":
            assert carriage==19
            bells.append(row)
        else:
            raise AssertionError(kind)
        assert int(ev["after"]) == carriage and 0<=carriage<=24
    assert bells == [1,3]
    assert ["".join(r).rstrip() for r in sheets.values()] == [
        "A LAMP ACROSS THE RIVER","SOMEONE LEFT IT ON","A LAMP ACROSS THE RIVER",
        "IT WAS OUT","INK UNDER INK","THE LIGHT HOLDS"]
    assert all(e["action"]=="return" for e in events if float(e["time"])>=75)
    return len(events)

def rejection_probes():
    for text,actions in [("<",((0,"load",1),)),("A"*25,((0,"load",1),)),("A",())]:
        try:
            compose(((1,text,"copy",1),),actions)
        except ValueError:
            continue
        raise AssertionError(f"Invalid score accepted: {text}")

def tape_correlation(source, memory, start, end, sr):
    # Compare what was delivered in the right ear, including the other tapes.
    dry = source[round(start*sr):round(end*sr)].mean(axis=1)
    stretched = signal.resample_poly(dry,4,3)
    dst = 87.2+(start-8.66)/.75
    wet = memory[round(dst*sr):round(dst*sr)+len(stretched),1]
    width = round(.020*sr)
    blocks = len(wet)//width
    def energy(x):
        return np.sqrt(np.mean(x[:blocks*width].reshape(blocks,width)**2,axis=1))
    matched = np.corrcoef(energy(stretched),energy(wet))[0,1]
    reversed_control = np.corrcoef(energy(stretched[::-1]),energy(wet))[0,1]
    return float(matched),float(reversed_control)

def main():
    count = replay()
    rejection_probes()
    sr = 48000
    _,copies,(mix,direct,mem)=make(sr)
    sha = hashlib.sha256(mix.astype("<f4",copy=False).tobytes()).hexdigest()
    assert report["pcm_f32le_sha256"] == sha
    assert np.max(abs(mix-direct-mem))<2e-7
    assert np.max(abs(mem[:24*sr]))==0
    assert copies[0]["end"]==32.4 and copies[0]["uncut_duration"]>6
    assert len({copies[i]["src_hash"] for i in (0,3,4,5,6)})==1
    assert [r["rate"] for r in copies[3:6]]==[.72,-.54,.43]
    assert len(copies)==9 and copies[-1]["source_marks"]==[
        {"action":"key","character":"R","source_time":8.784,"mapped_mark":87.36533},
        {"action":"return","character":"","source_time":9.65,"mapped_mark":88.52}]
    stroke = measure(direct,mem,sr)
    assert min(stroke.values())>3 and min(stroke["O"],stroke["S"])>6
    phrase_match = tape_correlation(direct,mem,8.66,11.08,sr)
    rail_match = tape_correlation(direct,mem,9.65,10.90,sr)
    assert phrase_match[0]>.85 and phrase_match[1]<.2
    assert rail_match[0]>.90 and rail_match[1]<.2
    decoded=decode(published)
    assert decoded.shape==mix.shape==(4608000,2)
    snr=10*np.log10(np.sum(mix**2)/np.sum((mix-decoded)**2))
    assert snr>13, snr
    assert abs(decoded).max()<1 and abs(decoded[-480:]).max()<.00001
    assert np.sum(mem[75*sr:]**2)>10*np.sum(direct[75*sr:]**2)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        lossless=Path(tmp)/"master.flac"
        encode(lossless,mix,sr)
        back=decode(lossless)
        error=float(abs(mix-back).max())
        assert back.shape==mix.shape and error<1.3e-7
        print(f"PCM24 FLAC round trip maximum absolute error {error:.9g}")
    print(f"Replayed {count} events; two margin bells; six lines, {len(copies)} tape entries")
    print("HOLDS, direct minus memory (120 ms per ink stroke, dB):", stroke)
    print("Coda, 20 ms envelope correlation (matched, reversed control):")
    print(f"  last R + carriage: {phrase_match[0]:.3f}, {phrase_match[1]:.3f}")
    print(f"  carriage alone: {rail_match[0]:.3f}, {rail_match[1]:.3f}")
    print(f"48 kHz master SHA256 {sha}")
    print(f"Released Opus decodes to {len(decoded)} stereo frames; SNR vs master {snr:.2f} dB")
    print("Stereo mix recombines from stems; physical bounds, dropout, tail and source lineage verified.")

if __name__=="__main__":
    main()
