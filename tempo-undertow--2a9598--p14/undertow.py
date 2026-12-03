"""Deterministic synthesis of Tempo Undertow. Render from anywhere with Python 3.10+."""
import argparse
import csv
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

HERE = Path(__file__).resolve().parent
RATE = 48000
LAYERS = range(-2, 2)
CYCLES = 3
# Harmonics are relative to the one fixed root. Each entry is
# (length s, attack s, amplitude decay s, harmonic weights, dry-noise mix, noise band Hz).
VOICES = {
    "wood": (.22, .0015, .049, [1, .32, .81, .04, .29], .07, (510, 3200)),
    "skin": (.36, .005, .090, [1, .58, .12], .12, (130, 950)),
    "clay": (.31, .0012, .071, [.83, .19, .32, .87, .09, .35], .05, (1400, 5100)),
    "shell": (.25, .002, .048, [.45, .08, .63, .14, .12, .63, .27, .45], .13, (2000, 6500)),
    "reed": (.63, .021, .142, [1, .08, .74, .06, .31, .02, .22], .055, (370, 1400)),
    "seed": (.13, .0009, .028, [.38, .08, .58, .09, .72], .52, (2600, 7600)),
    "buoy": (2.5, .080, .56, [1, .46, .28, .15], .025, (370, 1450)),
    "breath": (1.90, .23, .43, [.26, .09, .16], .82, (780, 3600)),
    "bell": (3.2, .006, .68, [.48, .09, .72, .28, .12, .55, .18], .03, (2200, 5400)),
}

@dataclass
class Hit:
    second: float
    chapter: int
    cycle: int
    layer: int | str
    beat: float | str
    role: str
    voice: str
    hz: float | str
    layer_gain: float
    level: float
    pan: float

def layer_gain(q):
    return math.cos(math.pi * q / 4) ** 2 if abs(q) < 2 else 0.0

def shape(points, progress):
    return float(np.interp(progress, np.linspace(0, 1, len(points)), points))

def clock_hits(chapter, cycle, config, period, beat_count, loop=False):
    """Place events by the inverse of integrated exponential tempo."""
    hits = []
    for layer in LAYERS:
        total = int(beat_count * 2**layer)
        for group in range(0, total, 8):
            parts = [(i, vel, "pulse") for i, vel in enumerate(config["pulse"])]
            parts.extend((i, vel, "answer") for i, vel in config["responses"])
            for offset, accent, role in parts:
                beat = group + offset
                u = math.log2(1 + beat / total)
                q = layer + u
                gain = layer_gain(q)
                progress = .47 if loop else (cycle + u) / CYCLES
                frequency = beat_count * math.log(2) * 2**q / period
                width = shape(config["width_shape"], progress)
                if role == "pulse":
                    voice = config["lead"]
                    pan = width * (.25 * q - (.45 if chapter == 2 else .10))
                    velocity = accent
                else:
                    voice = config["answer"]
                    pan = width * (.56 - .14 * q)
                    velocity = accent * shape(config["answer_shape"], progress)
                level = gain * velocity * shape(config["dynamics"], progress)
                hits.append(Hit(period*u, chapter, cycle+1, layer, beat, role,
                                voice, frequency, gain, level, pan))
    for u, voice, gain, pan in config["marks"]:
        progress = .47 if loop else (cycle + u) / CYCLES
        hits.append(Hit(u*period, chapter, cycle+1, "", "", "landmark", voice,
                        "", 1., gain*shape(config["dynamics"], progress), pan))
    return hits

def instrument(name, root):
    duration, attack, decay, weights, noise_mix, band = VOICES[name]
    t = np.arange(round(duration*RATE)) / RATE
    tone = np.zeros_like(t)
    for harmonic, weight in enumerate(weights, 1):
        # High modes die sooner, while their frequencies stay fixed.
        tone += weight * np.sin(2*np.pi*harmonic*root*t) * np.exp(-t*(harmonic-1)/(.30+4*decay))
    seed = 1301 + sum(map(ord, name))
    noise = np.random.default_rng(seed).standard_normal(len(t))
    noise = sosfilt(butter(2, band, btype="bandpass", fs=RATE, output="sos"), noise)
    noise /= np.sqrt(np.mean(noise**2))
    if name != "breath":
        noise *= np.exp(-t / max(.012, decay*.28))
    signal = (tone / max(weights) + noise_mix*noise) * (-np.expm1(-t/attack)) * np.exp(-t/decay)
    signal *= np.minimum(1.0, (duration-t)/.018)
    return (.47 * signal / np.max(abs(signal))).astype(np.float32)

def mix(hits, length, voices):
    result = np.zeros((round(length*RATE), 2), np.float32)
    for hit in hits:
        start = round(hit.second*RATE)
        clip = voices[hit.voice][:len(result)-start]
        angle = (np.clip(hit.pan, -1, 1)+1) * np.pi / 4
        for ch, scale in enumerate((np.cos(angle), np.sin(angle))):
            result[start:start+len(clip), ch] += clip * (hit.level*scale)
    dry = result.copy()
    for delay, gain, cross in ((.033,.13,True),(.057,.10,False),(.107,.075,True),
                               (.179,.043,False),(.271,.025,True)):
        n = round(delay * RATE)
        result[n:] += gain * (dry[:-n, ::-1] if cross else dry[:-n])
    return result

def score(params, period):
    hits = []
    for j, config in enumerate(params["chapters"]):
        for c in range(CYCLES):
            chunk = clock_hits(j+1, c, config, period, params["beats_per_cycle"])
            for h in chunk:
                h.second += (j*CYCLES+c)*period
            hits.extend(chunk)
    end = (len(params["chapters"])*CYCLES)*period
    hits.append(Hit(end, len(params["chapters"]), CYCLES, "", "", "coda", "buoy",
                    "", 1, .40, 0))
    return sorted(hits, key=lambda h:h.second)

def loop_audio(params, period, voices):
    # Let the previous iteration feed the new attack and fixed room response.
    events = []
    for c in range(3):
        chunk = clock_hits(2, 0, params["chapters"][1], period, params["beats_per_cycle"], loop=True)
        for h in chunk:
            h.second += c*period
        events.extend(chunk)
    frame = round(period*RATE)
    triplet = mix(events, 3*period, voices)
    return triplet[frame:2*frame]

def pcm(signal, scale):
    return np.rint(np.clip(signal * scale, -1, 1)*32767).astype("<i2")

def encode(path, samples, title, chapters=None):
    command = ["ffmpeg","-v","error","-y","-f","s16le","-ar",str(RATE),"-ac","2","-i","pipe:0",
               "-metadata","title="+title, "-metadata","artist=Tempo Undertow"]
    if chapters:
        for n,(start,label) in enumerate(chapters,1):
            ms = round(start*1000)
            clock = f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}"
            command += ["-metadata", f"CHAPTER{n:03}={clock}", "-metadata", f"CHAPTER{n:03}NAME={label}"]
    if path.suffix == ".opus":
        command += ["-c:a","libopus","-b:a","100k","-vbr","on"]
    command.append(str(path))
    subprocess.run(command, input=samples.tobytes(), check=True)

def render(params, period, dest):
    if not math.isfinite(period) or not 6 <= period <= 36:
        raise ValueError("period must be between 6 and 36 seconds")
    # All boundaries fall on PCM frames, including when a decimal period is requested.
    period = round(period * RATE) / RATE
    beats = params["beats_per_cycle"]
    if not isinstance(beats,int) or beats < 32 or beats % 32:
        raise ValueError("beats_per_cycle must be a positive multiple of 32 for the 8-beat cell")
    if len(params["chapters"]) != 3 or any(len(c["pulse"])!=8 for c in params["chapters"]):
        raise ValueError("three chapters with eight pulse accents are required")
    if not 0 < params["root_hz"] < RATE/16:
        raise ValueError("root frequency outside synthesis range")
    if params["tail_seconds"] < 3.5:
        raise ValueError("coda needs at least 3.5 seconds")
    dest.mkdir(exist_ok=True, parents=True)
    voices = {name:instrument(name,params["root_hz"]) for name in VOICES}
    hits = score(params, period)
    duration = 9*period+params["tail_seconds"]
    signal = mix(hits,duration,voices)
    loop = loop_audio(params,period,voices)
    scale = .81/max(float(np.max(abs(signal))),float(np.max(abs(loop))))
    timestamps = [(3*j*period,c["title"]) for j,c in enumerate(params["chapters"])]
    master_pcm = pcm(signal,scale)
    encode(dest/"undertow-master.flac",master_pcm,params["title"])
    encode(dest/"undertow.opus",master_pcm,params["title"],timestamps)
    encode(dest/"crosscurrent-loop.flac",pcm(loop,scale),"折流 / 一圈")
    with (dest/"events.csv").open("w",newline="") as f:
        rows = csv.DictWriter(f,fieldnames=list(asdict(hits[0])))
        rows.writeheader()
        for h in hits:
            rows.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in asdict(h).items()})
    (dest/"render.json").write_text(json.dumps(dict(sample_rate=RATE,duration=duration,events=len(hits),
        period=period,root_hz=params["root_hz"],linear_gain=scale,chapters=timestamps,
        piece_title=params["title"],cells=[{key:c[key] for key in ("lead","answer","pulse","responses")}
                                           for c in params["chapters"]]),indent=2,ensure_ascii=False)+"\n")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--score",type=Path,default=HERE/"score.json")
    p.add_argument("--period",type=float,help="seconds per tempo doubling (6–36, default from score)")
    p.add_argument("--out",type=Path,default=HERE/"media")
    args = p.parse_args()
    cfg = json.loads(args.score.read_text())
    try:
        render(cfg, cfg["period_seconds"] if args.period is None else args.period, args.out)
    except ValueError as exc:
        p.error(str(exc))

if __name__ == "__main__":
    main()
