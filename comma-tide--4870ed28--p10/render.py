"""Render the editable chamber score to aligned, lossless mono stems."""
import csv
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
TRACKS = ("drift", "mooring", "weft")


def plan(score):
    base = score["tonic_hz"]
    tonic = Fraction(1)
    t = 0
    rows = []

    def add(section, kind, note, duration, drift, fixed, end=None):
        nonlocal t
        target = drift if end is None else end
        rows.append(dict(section=section, kind=kind, note=note,
                         start_s=round(t, 6), duration_s=round(duration, 6),
                         drift_ratio=str(drift), target_ratio=str(target),
                         mooring_ratio=str(fixed), drift_hz=round(base*float(drift), 6),
                         mooring_hz=round(base*float(fixed), 6),
                         offset_cents=round(1200*math.log2(drift/fixed), 6),
                         target_cents=round(1200*math.log2(target/fixed), 6)))
        t += duration

    add("序 · 标桩", "intro", "C", score["intro_s"], tonic, tonic)
    for cycle in score["cycles"]:
        local = Fraction(1)
        for step, beats in zip(score["route"], cycle["beats"], strict=True):
            local *= Fraction(step["step"])
            add(cycle["section"], "step", step["note"], beats*cycle["beat_s"], tonic*local, local)
        tonic *= local*Fraction(score["close_step"])
        add(cycle["section"], "hold", "C", cycle["hold_s"], tonic, Fraction(1))
    coda = score["return"]
    add(coda["section"], "glide", "C", coda["glide_s"], tonic, Fraction(1), Fraction(1))
    add(coda["section"], "rest", "C", coda["rest_s"], Fraction(1), Fraction(1))
    return rows


def shape(t, duration, attack, release):
    rise = np.clip(t / attack, 0, 1)
    fall = np.clip((duration-t) / release, 0, 1)
    return np.sin(np.pi/2*rise)**2 * np.sin(np.pi/2*fall)**2


def phase(t, hz, to_hz=None, duration=None):
    if to_hz is None or hz == to_hz:
        return 2*np.pi*hz*t
    # Integral of a frequency ramp linear in cents; phase remains continuous.
    slope = np.log(to_hz/hz) / duration
    return 2*np.pi*hz*np.expm1(slope*t)/slope


def reed(p, t, duration, amp, plain=False):
    harmonics = 0.04 if plain else 0.14
    body = np.sin(p) + harmonics*np.sin(2*p) + 0.05*np.sin(3*p)
    return amp*body*shape(t, duration, min(.15,duration/4), min(.22,duration/3))


def bell(t, hz):
    z = np.zeros_like(t)
    for harmonic, weight, decay in [(1,1,2.6),(2,.43,5),(3,.23,7),(4,.1,10)]:
        z += weight*np.sin(2*np.pi*hz*harmonic*t)*np.exp(-decay*t)
    return z*shape(t,t[-1]+(t[1]-t[0]),.012,.1)


def render(score, rows):
    sr = score["sample_rate"]
    end = rows[-1]["start_s"] + rows[-1]["duration_s"]
    tracks = {k: np.zeros(round(end*sr)) for k in TRACKS}
    cycle_map = {c["section"]: c for c in score["cycles"]}
    for idx, r in enumerate(rows):
        start, dur = r["start_s"], r["duration_s"]
        a, b = round(start*sr), round((start+dur)*sr)
        t = np.arange(b-a)/sr
        hz, ref = r["drift_hz"], r["mooring_hz"]
        part = cycle_map.get(r["section"], score["return"])
        kind = r["kind"]
        if kind == "intro":
            # The pitch is first tapped, then taken over by the two reeds.
            tracks["weft"][a:b] += 0.23*bell(t,hz) + 0.10*bell(t,hz/2)
            take = round(.72*len(t))
            tracks["mooring"][a+take:b] += reed(phase(t[take:]-t[take],ref), t[take:]-t[take],dur-t[take],.21)
            continue
        drift_phase = phase(t, hz, score["tonic_hz"], dur) if kind=="glide" else phase(t,hz)
        tracks["drift"][a:b] += reed(drift_phase,t,dur,part["reed"],kind!="step")
        tracks["mooring"][a:b] += reed(phase(t,ref),t,dur,part["reed"]*.94,kind!="step")
        if kind == "step":
            step = score["route"][(idx-1) % (len(score["route"])+1)]
            pitches = [hz*float(Fraction(item)) for item in step["chord"]]
            # Sustained low string plus picked shells across the bar.
            tracks["weft"][a:b] += part["weft"]*.72*reed(phase(t,pitches[0]),t,dur,1)
            for fraction, voice, velocity in part["motif"]:
                k = round(fraction*len(t))
                tracks["weft"][a+k:b] += part["weft"]*velocity*bell(t[k:]-t[k],pitches[voice])
        if kind == "rest":
            # A last low aftertone; the two reeds have now reached unison.
            tracks["weft"][a:b] += part["weft"]*bell(t,ref/2)
    return tracks


def export(score, rows, tracks):
    directory = ROOT/"audio"
    directory.mkdir(exist_ok=True)
    # One gain across all stems. Sum integers so decoding reconstructs the exact mix.
    gain = .86*32767/max(abs(sum(tracks.values())))
    stems = {k: np.rint(v*gain).astype("<i2") for k,v in tracks.items()}
    master = np.sum(list(stems.values()), axis=0, dtype=np.int32)
    assert np.max(np.abs(master)) < 32767
    for name, pcm in {"comma-tide":master, **stems}.items():
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","s16le",
                        "-ar",str(score["sample_rate"]),"-ac","1","-i","pipe:0",
                        "-compression_level","8",str(directory/(name+".flac"))],
                       input=pcm.astype("<i2").tobytes(), check=True)
    (ROOT/"cues.js").write_text("const cues = " + json.dumps(rows,ensure_ascii=False,indent=2) + ";\n")
    with (ROOT/"cents.csv").open("w",newline="",encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    score = json.loads((ROOT/"score.json").read_text())
    rows = plan(score)
    export(score,rows,render(score,rows))
    print("Rendered",len(rows),"cues,",sum(r["duration_s"] for r in rows),"s")
