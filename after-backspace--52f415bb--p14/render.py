"""Offline score renderer for After Backspace. No prerecorded sources."""
import argparse
import csv
import hashlib
import json
import subprocess
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import signal
from score import COPIES, INK_ACCENTS, DURATION, SECTIONS, WIDTH, compose, page

SEED = 81347
TAU = 2 * np.pi

def clock(seconds, sr):
    return np.arange(round(seconds * sr)) / sr

def band(x, sr, low, high):
    return signal.sosfilt(signal.butter(2, [low, high], fs=sr, btype="bandpass", output="sos"), x)

def partials(t, modes):
    return sum(a * np.exp(-t / decay) * np.sin(TAU * hz * t) for hz, decay, a in modes)

def fade(x, sr, attack, release):
    for secs, rising in ((attack, True), (release, False)):
        n = min(len(x), max(1, round(secs * sr)))
        window = np.sin(np.linspace(0, np.pi/2, n)) ** 2
        if rising:
            x[:n] *= window
        else:
            x[-n:] *= window[::-1]
    return x

def instrument(e, sr, rng):
    """Each key has a felt stop, typebar attack, platen ring and release."""
    kind = e.action
    length = {"key":.23,"space":.26,"back":.31,"load":1.08,"lift":1.35,"return":1.43,"bell":2.45}[kind]
    t = clock(length, sr)
    n = rng.normal(0, 1, len(t))
    wobble = rng.uniform(.985, 1.015)
    if kind == "key":
        idx = ord(e.character) - 65
        f = (235, 268, 321, 360, 418, 470, 543)[idx % 7] * wobble
        # Three families of resonant lengths; the ringing platen links them.
        x = partials(t, [(f,.044,.31), (f*2.74,.026,.22), (127,.06,.15)])
        x += band(n,sr,1150+60*(idx % 5),4600) * np.exp(-t/.007) * 1.9
        later = np.maximum(t-.033-.002*(idx%4),0)
        x += (t > .033+.002*(idx%4)) * np.exp(-later/.009) * (.30*np.sin(TAU*690*later)+.30*n)
    elif kind == "space":
        x = partials(t, [(108,.05,.54),(183,.036,.32),(585,.023,.18)])
        x += .31 * band(n,sr,95,1450) * np.exp(-t/.018)
    elif kind == "back":
        # Pawl catches twice with unequal spacing; its pitch bends upward.
        x = np.zeros_like(t)
        for delay, gain in ((0,.65),(.045,.80),(.10,.27)):
            u = np.maximum(0,t-delay)
            x += (t>delay) * gain * np.exp(-u/.030) * (np.sin(TAU*(510*u+5100*u*u))+.45*n)
    elif kind == "bell":
        x = partials(t, [(1194,.55,.70),(2510,.29,.25),(3269,.19,.18),(688,.72,.16)])
        x *= 1-np.exp(-t/.003)
    elif kind == "return":
        # Teeth spread toward the stop; a steel latch answers the rail.
        travel = .62 + .32 * e.before / WIDTH
        u = np.minimum(t/travel,1)
        teeth = np.maximum(0,np.cos(TAU*(.30+23*u-6*u*u)))**10
        x = band(n,sr,450,4100) * teeth * (t<travel) * np.sin(np.pi*u)**.5 * .75
        x += band(n,sr,250,1900) * (t<travel) * np.sin(np.pi*u) * .21
        v = np.maximum(t-travel, 0)
        x += (t>=travel)*partials(v,[(87,.108,.88),(216,.066,.43),(830,.048,.34)])
    else:
        # Paper flex and fibres brushing the platen: different envelopes on exit.
        move = np.sin(np.pi*t/length)**1.2
        swells = .20 + .80*np.sin(np.pi*(1.45 if kind=="load" else 2.22)*t/length)**4
        x = band(n,sr,850,6400)*move*swells*.51
        x += .14 * band(n,sr,90,580)*move
        if kind == "load":
            x += partials(t,[(168,.072,.46),(610,.033,.28)])
    return fade(x*e.gain, sr, .0006, .012)

def place(track, x, start, pan, sr):
    i = round(start*sr)
    n = min(len(x), len(track)-i)
    angle = (float(pan)+1) * np.pi/4
    track[i:i+n,0] += x[:n]*np.cos(angle)
    track[i:i+n,1] += x[:n]*np.sin(angle)

def room(x, sr):
    # Reflections take a different interaural route; dry onset stays in place.
    y = x.copy()
    for ms, gains, swap in ((17,(.13,.08),False),(31,(.10,.14),True),(59,(.08,.06),True),
                             (97,(.05,.08),False),(145,(.044,.03),True),(211,(.028,.036),False)):
        d = round(ms*sr/1000)
        source = x[:-d,::-1] if swap else x[:-d]
        y[d:] += source * np.array(gains,np.float32)
    return y

def make(sr):
    events = compose()
    rng = np.random.default_rng(SEED)
    direct = np.zeros((DURATION*sr,2), np.float32)
    for e in events:
        if e.action in ("key","space","back","bell"):
            pan = -.48 + .96*e.before/WIDTH
        else:
            pan = {"load":-.45,"lift":.42,"return":-.14}[e.action]
        place(direct, instrument(e,sr,rng),e.time,pan,sr)

    memory = np.zeros_like(direct)
    copies = []
    for j,(dst,a,b,speed,level,cutoff,pan,release) in enumerate(COPIES):
        source = direct[round(a*sr):round(b*sr)].mean(axis=1)
        ratio = Fraction(str(abs(speed)))
        inp = source if speed>0 else source[::-1]
        tape = signal.resample_poly(inp,ratio.denominator,ratio.numerator)
        dur = len(tape)/sr
        # The first returning carriage physically cuts this impression.
        if j == 0:
            tape = tape[:round((32.4-dst)*sr)]
            release = .055
        # Body resonances bloom out of the same tape as real-time typing retreats.
        base = signal.sosfilt(signal.butter(3,cutoff,fs=sr,output="sos"),tape)
        resonance = np.zeros_like(base)
        for f, gain in ((146.83,.80),(220.0,.77),(329.63,.52),(369.99,.34)):
            bq, aq = signal.iirpeak(f, 28+6*j, fs=sr)
            resonance += gain * signal.lfilter(bq,aq,base)
        memory_gain = 3 + j*1.6
        take = fade(level*(base+memory_gain*resonance),sr,.026,release)
        place(memory,take,dst,pan,sr)
        markers = []
        for e in events:
            if a <= e.time < b:
                elapsed = (e.time-a)/speed if speed>0 else (b-e.time)/abs(speed)
                if elapsed < len(take)/sr:
                    markers.append(dict(action=e.action, character=e.character, source_time=e.time,
                                        mapped_mark=round(dst+elapsed,5)))
        copies.append(dict(take=j+1,start=dst,end=round(dst+len(take)/sr,5),
                           src_start=a,src_end=b,src_hash=hashlib.sha256(source.tobytes()).hexdigest(),
                           rate=speed,uncut_duration=round(dur,5),cutoff=cutoff,
                           gain=level,pan=pan,source_marks=markers))
    direct, memory = room(direct,sr), room(memory,sr)
    # Brief, rounded fader movements on the wet tape bus expose two live strokes.
    # These begin 28 ms before the hammer, hold through the 120 ms stroke,
    # then return to unity over 90 ms. Other words retain their original balance.
    for strike, depth in INK_ACCENTS:
        start = round((strike-.028)*sr)
        t = np.arange(round(.248*sr)) / sr
        opening = np.clip(t/.028,0,1)
        closing = np.clip((.248-t)/.09,0,1)
        envelope = np.sin(np.pi/2*np.minimum(opening, closing))**2
        memory[start:start+len(t)] *= (10**(-depth*envelope/20))[:,None]
    mix = direct + memory
    scale = .845 / np.max(np.abs(mix))
    return events, copies, (mix*scale, direct*scale, memory*scale)

def encode(path,x,sr):
    path = Path(path)
    formats = {".wav":["-c:a","pcm_s24le"],".flac":["-c:a","flac","-sample_fmt","s32","-bits_per_raw_sample","24"],
               ".opus":["-c:a","libopus","-b:a","88k","-application","audio","-vbr","on"]}
    if path.suffix not in formats:
        raise ValueError("Choose .wav, .flac or .opus")
    command = ["ffmpeg","-hide_banner","-loglevel","error","-y","-f","f32le","-ar",str(sr),"-ac","2","-i","-",
               "-metadata","title=退格以后 / After Backspace","-metadata","artist=Codex 自主研发实验室",*formats[path.suffix],str(path)]
    subprocess.run(command,input=x.astype("<f4",copy=False).tobytes(),check=True)

def db(x):
    return round(float(10*np.log10(max(1e-14,np.mean(x.astype(np.float64)**2)))),2)

def evidence(folder, events, copies, tracks, sr):
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/"events.csv").open("w",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(asdict(events[0])))
        w.writeheader()
        w.writerows(asdict(e) for e in events)
    mix,direct,memory = tracks
    report = dict(rate=sr,seconds=DURATION,seed=SEED,events=len(events),copies=copies,
                  page=page(events),peak=float(abs(mix).max()),last_second_peak=float(abs(mix[-sr:]).max()),
                  pcm_f32le_sha256=hashlib.sha256(mix.astype("<f4",copy=False).tobytes()).hexdigest(),
                  stereo_correlation=round(float(np.corrcoef(mix.T)[0,1]),5),sections=[])
    for (a,name),b in zip(SECTIONS,[24,49,75,96]):
        s=slice(sr*a,sr*b)
        report["sections"].append(dict(name=name,start=a,end=b,mix_rms_dbfs=db(mix[s]),
                                       direct_rms_dbfs=db(direct[s]),memory_rms_dbfs=db(memory[s])))
    (folder/"render.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path,help="Rendered .wav (PCM24), .flac or .opus file")
    parser.add_argument("--rate",type=int,choices=(24000,48000),default=48000)
    parser.add_argument("--evidence",type=Path,help="Write action score and render measurements")
    parser.add_argument("--stems",type=Path,help="Write synchronous 24-bit direct and memory FLACs")
    args = parser.parse_args()
    events,copies,tracks=make(args.rate)
    encode(args.output,tracks[0],args.rate)
    if args.stems:
        args.stems.mkdir(parents=True,exist_ok=True)
        for title,x in zip(("direct","memory"),tracks[1:]):
            encode(args.stems/(title+".flac"),x,args.rate)
    if args.evidence:
        evidence(args.evidence,events,copies,tracks,args.rate)
    print(f"{args.output} | {DURATION} s | {args.rate} Hz | stereo | {len(events)} machine events | {len(copies)} tape entries")

if __name__=="__main__":
    main()
