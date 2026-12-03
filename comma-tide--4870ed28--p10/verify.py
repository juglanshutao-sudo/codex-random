"""Verify the release by measuring decoded samples. --play also captures FFplay's SDL output."""
import argparse
import csv
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.signal import butter, find_peaks, hilbert, sosfiltfilt

ROOT = Path(__file__).resolve().parent
AUDIO = ROOT/"audio"
NAMES = ["comma-tide","drift","mooring","weft"]


def read(name):
    file = str(AUDIO/(name+".flac"))
    info = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",file]))["streams"][0]
    assert info["codec_name"]=="flac" and info["channels"]==1 and info["sample_fmt"]=="s16"
    raw = subprocess.check_output(["ffmpeg","-loglevel","error","-i",file,"-f","s16le","-"])
    return int(info["sample_rate"]),np.frombuffer(raw,"<i2").astype(np.int32)


def pitch(signal, sr):
    s = signal.astype(float)
    i = np.nonzero((s[:-1]<=0)&(s[1:]>0))[0]
    crossings = i-s[i]/(s[i+1]-s[i])
    return sr*(len(crossings)-1)/(crossings[-1]-crossings[0])


def playback():
    with tempfile.TemporaryDirectory(dir=ROOT/"evidence") as temp:
        for name in NAMES:
            file = Path(temp)/(name+".raw")
            env = dict(os.environ, SDL_AUDIODRIVER="disk", SDL_DISKAUDIOFILE=str(file), SDL_DISKAUDIODELAY="5")
            subprocess.run(["ffplay","-loglevel","error","-nodisp","-autoexit","-ss","9.2","-t","5.3",
                            str(AUDIO/(name+".flac"))],env=env,check=True,timeout=15,
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            rendered = np.fromfile(file,"<i2").astype(float)
            assert np.count_nonzero(rendered)>15000
            print(f"SDL disk playback {name:12s}  frames={len(rendered)}  peak={max(abs(rendered)):.0f}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--play",action="store_true")
    p.add_argument("--excerpt",action="store_true", help="export four measured windows for immediate listening")
    args = p.parse_args()
    with (ROOT/"cents.csv").open() as fp:
        cues = list(csv.DictReader(fp))
    scores = json.loads((ROOT/"score.json").read_text())
    sr = scores["sample_rate"]
    audio = {}
    for name in NAMES:
        rate,audio[name]=read(name)
        assert rate==sr
    a = audio["comma-tide"]
    assert len(a)==round((float(cues[-1]["start_s"])+float(cues[-1]["duration_s"]))*sr)
    assert np.array_equal(a,audio["drift"]+audio["mooring"]+audio["weft"])
    assert abs(a).max()<32767 and a[0]==a[-1]==0
    print(f"FLAC {sr} Hz mono s16 | {len(a)} samples | {len(a)/sr:.2f} s | master peak {20*np.log10(abs(a).max()/32767):.2f} dBFS")
    print("Decoded stem-sum residual: 0 PCM counts")
    # Check both sides of each seam; each instrument reaches zero there.
    seams = [round(float(r["start_s"])*sr) for r in cues[1:]]
    seam_max = max(abs(track[s]-track[s-1]) for track in audio.values() for s in seams)
    assert seam_max<=2
    print("Maximum cue-boundary step:",seam_max,"PCM counts")
    def slab(name,start,length):
        return audio[name][round(start*sr):round((start+length)*sr)]
    tonic = scores["tonic_hz"]
    holds = [r for r in cues if r["kind"]=="hold"]
    slices = []
    for n, r in enumerate(holds,1):
        start = float(r["start_s"])+.28
        duration = float(r["duration_s"])-.56
        drift = pitch(slab("drift",start,duration),sr)
        ref = pitch(slab("mooring",start,duration),sr)
        assert abs(ref-tonic)<.007 and abs(drift-ref*(81/80)**n)<.007
        z = slab("comma-tide",start,duration)
        band = butter(4,[.85*tonic,1.15*tonic],btype="band",fs=sr,output="sos")
        env = abs(hilbert(sosfiltfilt(band,z)))
        peaks = find_peaks(env, distance=int(sr/(1.4*(drift-ref))),prominence=.25*np.max(env))[0]
        inside = peaks[(peaks>.13*sr)&(peaks<(duration-.13)*sr)]
        beats = sr*(len(inside)-1)/(inside[-1]-inside[0])
        assert abs(beats-(drift-ref))<.03
        cents = 1200*np.log2(drift/ref)
        assert abs(cents-float(r["offset_cents"]))<.02
        slices.append(slab("comma-tide",start,2.5))
        print(f"{r['section']} {start-.28:5.2f}s   reeds {drift:.4f} / {ref:.4f} Hz   offset {cents:.4f} cents   envelope {beats:.4f} beats/s")
    glide = next(r for r in cues if r["kind"]=="glide")
    start, duration = float(glide["start_s"]),float(glide["duration_s"])
    checkpoints = []
    for fraction in (.1,.4,.7,.9):
        time = fraction*duration
        observed = pitch(slab("drift",start+time-.07,.14),sr)
        target = tonic*(81/80)**(len(holds)*(1-fraction))
        assert abs(observed-target)<.02
        checkpoints.append(round(float(observed),3))
    rest = pitch(slab("drift",float(cues[-1]["start_s"])+.3,1),sr)
    assert abs(rest-tonic)<.007
    print("Retuning at 10%, 40%, 70%, 90%:",checkpoints,"Hz; last stable note",round(rest,4),"Hz")
    if args.excerpt:
        slices.append(slab("comma-tide",float(cues[-1]["start_s"])+.28,2.5))
        parts = []
        for sound in slices:
            clip = sound.astype(float)
            ramp = np.linspace(0,1,round(.02*sr))
            clip[:len(ramp)] *= ramp
            clip[-len(ramp):] *= ramp[::-1]
            if parts:
                parts.append(np.zeros(round(.35*sr)))
            parts.append(clip)
        comparison = np.rint(np.concatenate(parts)).astype("<i2")
        subprocess.run(["ffmpeg","-loglevel","error","-y","-f","s16le","-ar",str(sr),"-ac","1","-i","pipe:0",
                        str(ROOT/"evidence/landings.flac")],input=comparison.tobytes(),check=True)
        print("4-window audition excerpt:",len(comparison)/sr,"s")
    if args.play:
        playback()


if __name__=="__main__":
    main()
