"""Render the pin-wheel chamber piece from a JSON score, without sample files."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import tempfile
import wave

import numpy as np

from wire import released_wire

RINGS = ("pallet", "winder", "reed", "comb", "case")
COLUMNS = ("step", "act", "frame", "sec", "ring", "tooth", "action", "energy_in",
           "energy_out", "midi", "gain", "pan", "noise_seed")


def number(value, where, lo, hi, integral=False):
    valid = type(value) is int if integral else type(value) in (int, float)
    if not valid or not lo <= value <= hi:
        raise ValueError(f"{where} must be {'an integer' if integral else 'a number'} in [{lo}, {hi}]")
    return value


def keys(obj, names, where):
    if not isinstance(obj, dict) or set(obj) != set(names):
        raise ValueError(f"{where} requires exactly these keys: {', '.join(names)}")


def sequence(items, where, lo, hi):
    if not isinstance(items, list) or not lo <= len(items) <= hi:
        raise ValueError(f"{where} must be a list with {lo} to {hi} elements")
    return items


def validate(score):
    keys(score, ("title", "seed", "sample_rate", "spring", "rings", "acts"), "score")
    if not isinstance(score["title"], str) or not score["title"].strip():
        raise ValueError("title must contain text")
    number(score["seed"], "seed", 0, 2**32-1, True)
    number(score["sample_rate"], "sample_rate", 16000, 48000, True)
    s = score["spring"]
    keys(s, ("capacity", "initial", "wind_gain", "cost"), "spring")
    cap = number(s["capacity"], "capacity", 1, 1000, True)
    number(s["initial"], "initial", 0, cap, True)
    number(s["wind_gain"], "wind_gain", 0, cap, True)
    number(s["cost"], "cost", 1, cap, True)
    keys(score["rings"], RINGS, "rings")
    for name, gear in score["rings"].items():
        keys(gear, ("teeth", "phase", "direction", "pins"), name)
        n = number(gear["teeth"], name+" teeth", 1, 200, True)
        number(gear["phase"], name+" phase", 0, n-1, True)
        number(gear["direction"], name+" direction", -1, 1, True)
        if gear["direction"] == 0:
            raise ValueError(name+" direction must be +1 or -1")
        pins = sequence(gear["pins"], name+" pins", 0, n)
        for pin in pins:
            number(pin, name+" pin", 0, n-1, True)
        if len(set(pins)) != len(pins):
            raise ValueError(name+" pins must be distinct")
    acts = sequence(score["acts"], "acts", 1, 32)
    for a in acts:
        keys(a, ("name", "steps", "speed", "root", "notes", "gains"), "act")
        if not isinstance(a["name"], str) or not a["name"].strip():
            raise ValueError("act name must contain text")
        number(a["steps"], "steps", 1, 1200, True)
        for v in sequence(a["speed"], "speed", 2, 2):
            number(v, "steps per second", 1, 24)
        number(a["root"], "root MIDI", 32, 72, True)
        for v in sequence(a["notes"], "notes", 1, 64):
            number(v, "semitones", -12, 24, True)
        for v in sequence(a["gains"], "gains", 5, 5):
            number(v, "gain", 0, 2)


def timeline(score, seed):
    spring = score["spring"]
    sr = score["sample_rate"]
    energy = spring["initial"]
    step = 0
    elapsed = 0.12
    counts = dict.fromkeys(RINGS, 0)
    events, chapters = [], []
    for act_ix, act in enumerate(score["acts"], 1):
        start = elapsed
        for local in range(act["steps"]):
            progress = local / max(1, act["steps"]-1)
            speed = (1-progress)*act["speed"][0] + progress*act["speed"][1]
            for track, name in enumerate(RINGS):
                gear = score["rings"][name]
                tooth = (gear["phase"] + gear["direction"]*step) % gear["teeth"]
                if tooth not in gear["pins"]:
                    continue
                before = energy
                visit = counts[name]
                counts[name] += 1
                action = "strike"
                notes = act["notes"]
                pitch = act["root"] + notes[visit % len(notes)]
                angle = math.tau*tooth/gear["teeth"]
                pan = 0.61*math.sin(angle)
                if name == "pallet":
                    action = "entry" if visit % 2 == 0 else "exit"
                    pitch, pan = (78, -0.57) if action == "entry" else (72, 0.48)
                elif name == "winder":
                    action = "wind"
                    energy = min(spring["capacity"], energy + spring["wind_gain"])
                    pan = -0.44 + 0.18*math.cos(angle)
                elif name == "reed":
                    action = "release" if energy >= spring["cost"] else "held"
                    if action == "release":
                        energy -= spring["cost"]
                    pan = 0.17 + pan
                elif name == "comb":
                    pitch += 12
                elif name == "case":
                    pitch = act["root"] - 12 + (7 if visit % 3 == 1 else 0)
                    pan *= 0.3
                offset = (0, 0.009, 0.020, 0.033, 0.004)[track]
                frame = round((elapsed + offset)*sr)
                accent = 0.80 + 0.20*math.cos(angle)
                gain = round(act["gains"][track] * accent, 6)
                noise_seed = int(np.random.SeedSequence([seed, step, track]).generate_state(1)[0])
                events.append(dict(zip(COLUMNS, (step, act_ix, frame, round(frame/sr, 6),
                                  name, tooth, action, before, energy, pitch, gain,
                                  round(pan, 6), noise_seed))))
            elapsed += 1/speed
            step += 1
        chapters.append(dict(name=act["name"], start=round(start, 6), end=round(elapsed, 6)))
    if elapsed > 240:
        raise ValueError("score exceeds the 240 second render limit")
    # Rows stay in mechanism order within a step so the energy ledger chains.
    return events, chapters, round((elapsed + 2.8)*sr)


def modes(t, freq, partials):
    signal = np.zeros_like(t)
    nyquist = 0.5/(t[1]-t[0])
    for ratio, level, decay in partials:
        if freq*ratio < 0.9*nyquist:
            signal += level * np.sin(math.tau*freq*ratio*t) * np.exp(-t/decay)
    return signal


def timbre(e, sr, capacity):
    ring = e["ring"]
    rng = np.random.Generator(np.random.PCG64(e["noise_seed"]))
    f = 440 * 2 ** ((e["midi"]-69)/12)
    seconds = dict(pallet=0.11, winder=0.32, reed=2.45, comb=1.18, case=1.65)[ring]
    t = np.arange(round(sr*seconds))/sr
    n = rng.uniform(-1, 1, len(t))
    if ring == "pallet":
        sound = modes(t, f, [(1,.34,.018),(3.18,.18,.010),(5.41,.13,.008)])
        sound += 0.35*n*np.exp(-t/.004)
    elif ring == "winder":
        # Friction rises into a short train of progressively wider teeth.
        scrape = np.sin(math.tau*(79*t - 68*t*t))**8
        sound = .18*scrape*n*np.minimum(1,t/.025)*np.exp(-t/.077)
        sound += modes(t, f*1.86, [(1,.16,.028),(2.37,.10,.049)])
    elif ring == "reed":
        charge = e["energy_in"]/capacity
        sound = released_wire(t, f, charge, rng)
        # Weak body modes and the contact transient sit under the wire.
        sound += modes(t, f, [(1,.12,.28),(2.015,.10,.19),(3.13,.06,.105)])
        sound += (.12+.14*charge)*n*np.exp(-t/.009)
    elif ring == "comb":
        sound = modes(t, f, [(1,.29,.23),(2.72,.12,.075),(4.62,.09,.051)])
        sound += .14*n*np.exp(-t/.005)
    else:
        sound = modes(t, f, [(1,.59,.34),(2.51,.14,.13),(4.77,.09,.058)])
        sound += .09*n*np.exp(-t/.011)
    sound *= np.minimum(1,t/.0018)*np.minimum(1,(seconds-t)/.025)
    return sound


def synthesize(score, events, frames, score_end):
    sr = score["sample_rate"]
    mix = np.zeros((frames, 2))
    for e in events:
        if e["action"] == "held" or e["gain"] == 0:
            continue
        signal = timbre(e, sr, score["spring"]["capacity"])*e["gain"]
        start = e["frame"]
        angle = math.pi*(1+e["pan"])/4
        position = np.array([math.cos(angle), math.sin(angle)])
        mix[start:start+len(signal)] += signal[:, None]*position
    # Short case reflections use separate paths from a frozen dry signal.
    dry = mix.copy()
    for delay, level, swap in [(0.027,.16,True),(.047,.11,False),(.083,.075,True),(.139,.044,False)]:
        offset = round(sr*delay)
        taps = dry[:, ::-1] if swap else dry
        mix[offset:] += level*taps[:-offset]
    peak = np.max(abs(mix))
    if peak:
        mix *= 0.80/peak
    # Preserve the written final beat, then let the last sounding mode set the
    # release length. Finish with 180 ms under -78 dBFS and a 50 ms fade.
    active = np.flatnonzero(np.max(np.abs(mix), axis=1) > 10 ** (-78/20))
    last_active = int(active[-1])+1 if active.size else 0
    stop = min(frames, max(round(score_end*sr), last_active) + round(.180*sr))
    mix = mix[:stop]
    fade = min(len(mix), round(.050*sr))
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return np.rint(mix*32767).astype("<i2")


def write_outputs(score, seed, out):
    validate(score)
    events, chapters, frames = timeline(score, seed)
    names = ["master.wav", "events.csv", "session.json"]
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"{out} already exists and holds data; choose a fresh output folder")
    audio = synthesize(score, events, frames, chapters[-1]["end"])
    # Publish one complete directory. A competing renderer cannot replace a
    # nonempty destination, including one that appeared while we were mixing.
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".quiet-escapement-") as scratch:
        tmp = Path(scratch)
        with wave.open(str(tmp/names[0]), "wb") as w:
            w.setparams((2, 2, score["sample_rate"], 0, "NONE", "not compressed"))
            w.writeframes(audio.tobytes())
        with (tmp/names[1]).open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(events)
        manifest = dict(title=score["title"], seed=seed, sample_rate=score["sample_rate"],
                        frames=len(audio), chapters=chapters,
                        sha256={n: hashlib.sha256((tmp/n).read_bytes()).hexdigest() for n in names[:2]})
        (tmp/names[2]).write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n")
        tmp.replace(out)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--seed", type=int, help="override the excitation seed (0 to 4294967295)")
    args = parser.parse_args()
    try:
        score = json.loads(args.score.read_text(encoding="utf-8"))
        validate(score)
        seed = score["seed"] if args.seed is None else number(args.seed,"seed",0,2**32-1,True)
        manifest = write_outputs(score, seed, args.out)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Score error: {exc}\n")
    print(f"{manifest['frames']/manifest['sample_rate']:.3f} s  {args.out/'master.wav'}")

if __name__ == "__main__":
    main()
