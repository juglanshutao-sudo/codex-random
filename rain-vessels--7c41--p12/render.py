"""Seeded rain performance. Run python render.py --help from any directory."""
import argparse
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import re
import tempfile
import os
import subprocess

import numpy as np

from acoustics import parameters, save_wav, voice
from draw_score import draw

BASE = Path(__file__).resolve().parent


def number(value, name, minimum, maximum, strict=False):
    if type(value) not in (int, float) or not math.isfinite(value) or not minimum <= value <= maximum or (strict and value == minimum):
        raise ValueError(f"{name} must be {'greater than' if strict else 'at least'} {minimum} and at most {maximum}")


def validate(scene):
    rate = scene["sample_rate"]
    if type(rate) is not int or rate not in (22050, 24000, 32000, 44100, 48000):
        raise ValueError("choose a supported sample rate from 22050, 24000, 32000, 44100, 48000")
    number(scene["duration_s"], "duration_s", 0.25, 180)
    if type(scene["seed"]) is not int:
        raise ValueError("seed must be an integer")
    vessels = scene["vessels"]
    if not 1 <= len(vessels) <= 8:
        raise ValueError("use one to eight vessels")
    ids = set()
    for v in vessels:
        key = v["id"]
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,23}", key) or key in ids:
            raise ValueError("each vessel needs a distinct short lowercase id")
        ids.add(key)
        if not v["modes_hz"] or len(v["modes_hz"]) != len(v["weights"]) or len(v["weights"]) > 16:
            raise ValueError("supply one weight for each of one to sixteen modes")
        for hz in v["modes_hz"]:
            number(hz, "modes_hz", 20, rate / 2 - 1)
        for weight in v["weights"]:
            number(weight, "weight", 0, 4)
        for field, lo, hi in [("pan",-1,1),("ring_s",0.004,0.38),("initial",0,1),
                              ("leak_per_s",0,5),("capacity",0.05,10000),("bubble_hz",80,1800)]:
            number(v[field], field, lo, hi)
    start = 0
    for section in scene["sections"]:
        number(section["end"], "section end", start, scene["duration_s"], strict=True)
        start = section["end"]
        if section["start_state"] not in ("mist", "sheet"):
            raise ValueError("start_state must be mist or sheet")
        for field in ["rates", "switch_per_s", "targets"]:
            size = len(vessels) if field == "targets" else 2
            if len(section[field]) != size:
                raise ValueError(f"{field} needs {size} values")
            for value in section[field]:
                number(value, field, 0, 100)
        if sum(section["targets"]) <= 0:
            raise ValueError("each section must have a reachable vessel")
    if start != scene["duration_s"]:
        raise ValueError("section end times must cover the full piece")
    for drop in scene["eave_drops"]:
        if drop["vessel"] not in ids:
            raise ValueError(f"unknown eave target {drop['vessel']!r}")
        number(drop["time"], "eave time", 0, scene["duration_s"])
        if round(drop["time"] * rate) >= round(scene["duration_s"] * rate):
            raise ValueError("eave onset must lie inside the audio")
        number(drop["volume"], "volume", 0.12, 2)
        number(drop["contact"], "contact", 0, 1)


def itinerary(scene, seed):
    """Continuous-time two-state Markov chain; reset to scored state at each section."""
    weather = random.Random(f"rain-vessels:weather:{seed}")
    drops = random.Random(f"rain-vessels:arrivals:{seed}")
    details = random.Random(f"rain-vessels:droplets:{seed}")
    spans, events = [], []
    start = 0
    ids = [v["id"] for v in scene["vessels"]]
    for section in scene["sections"]:
        end = section["end"]
        state = int(section["start_state"] == "sheet")
        cursor = start
        while cursor < end:
            hazard = section["switch_per_s"][state]
            stop = min(end, cursor + weather.expovariate(hazard)) if hazard else end
            density = section["rates"][state]
            spans.append(dict(start=cursor, end=stop, section=section["name"],
                              state=["mist","sheet"][state], arrivals_per_s=density))
            t = cursor
            if density:
                while True:
                    t += drops.expovariate(density)
                    if t >= stop:
                        break
                    events.append(dict(time=t, vessel=details.choices(ids, section["targets"])[0],
                                       volume=details.triangular(0.25,1.25,0.50),
                                       contact=details.random(), origin="rain"))
            cursor = stop
            state = 1 - state
        start = end
    events.extend(dict(d, origin="eave") for d in scene["eave_drops"])
    events.sort(key=lambda e: e["time"])
    ends = [x["end"] for x in spans]
    for i, event in enumerate(events):
        span = spans[bisect.bisect_right(ends, event["time"])]
        event.update(id=i+1, state=span["state"], section=span["section"],
                     sample=min(round(scene["duration_s"] * scene["sample_rate"])-1,
                                round(event["time"] * scene["sample_rate"])),
                     grain_seed=details.getrandbits(32))
    return events, spans


def hydrology(scene, events):
    """Drain exponentially between hits, then add relative volume and clip overflow."""
    records = []
    rate = scene["sample_rate"]
    by_id = {v["id"]: v for v in scene["vessels"]}
    last = {key: (0, v["initial"]) for key, v in by_id.items()}
    for event in events:
        key, frame, volume = event["vessel"], event["sample"], event["volume"]
        v = by_id[key]
        previous, level = last[key]
        before = level * math.exp(-v["leak_per_s"] * (frame - previous) / rate)
        total = before + volume / v["capacity"]
        after = min(1.0, total)
        last[key] = (frame, after)
        p = parameters(v, before, volume, event["contact"])
        records.append(dict(event=event["id"], sample=frame, time_s=frame/rate, section=event["section"],
                            weather=event["state"], origin=event["origin"], vessel=key, volume=volume,
                            selector=event["contact"], fill_before=before, fill_after=after,
                            overflow=max(0,total-1), pan=v["pan"], grain_seed=event["grain_seed"], **p))
    return records


def spatialise(mono, vessel, rate):
    angle = (vessel["pan"] + 1) * math.pi / 4
    direct = np.array([math.cos(angle), math.sin(angle)])
    stereo = mono[:, None] * direct
    # Shallow reflected paths from a back wall and the opposite lip of the porch.
    for delay, amount, opposite in [(0.021,0.105,True),(0.039,0.049,False),(0.068,0.033,True)]:
        n = int(rate * delay)
        if n < len(mono):
            stereo[n:] += mono[:-n,None] * (direct[::-1] if opposite else direct) * amount
    return stereo


FIELDS = ["event","sample","time_s","section","weather","origin","vessel","volume","selector","fill_before",
          "fill_after","overflow","pan","grain_seed","contact","ring_hz","decay_s","bubble_hz"]


def table(path, names, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=names)
        writer.writeheader()
        writer.writerows(rows)


def write_performance(scene, seed, out):
    validate(scene)
    events, spans = itinerary(scene, seed)
    records = hydrology(scene, events)
    rate, frames = scene["sample_rate"], round(scene["duration_s"] * scene["sample_rate"])
    out.mkdir(parents=True, exist_ok=True)
    stem_dir = out / "stems"
    stem_dir.mkdir(exist_ok=True)
    stems = {}
    for vessel in scene["vessels"]:
        mono = np.zeros(frames)
        for row in records:
            if row["vessel"] != vessel["id"]:
                continue
            # Split microstructure domains per event; paired rerenders retain the same grains.
            note = voice(vessel, row["fill_before"], row["volume"], row["selector"], row["grain_seed"], rate)
            start = row["sample"]
            count = min(len(note), frames - start)
            mono[start:start+count] += note[:count]
        stems[vessel["id"]] = spatialise(mono, vessel, rate)
    mix = sum(stems.values())
    absolute_peak = max(float(np.abs(track).max()) for track in [mix,*stems.values()])
    gain = 0.84 / absolute_peak if absolute_peak > 0 else 1
    save_wav(out / "rain-vessels.wav", mix * gain, rate)
    for key, track in stems.items():
        pcm = np.rint(track * gain * 32767).astype("<i2")
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-f","s16le","-ar",str(rate),"-ac","2",
                        "-i","pipe:0","-map_metadata","-1","-c:a","flac","-compression_level","8",
                        str(stem_dir/f"{key}.flac")], input=pcm.tobytes(), check=True)
    table(out/"events.csv", FIELDS, records)
    table(out/"weather.csv", ["section","state","start","end","arrivals_per_s"], spans)
    score = dict(scene)
    score["seed"] = seed
    (out/"performance.json").write_text(json.dumps(score, ensure_ascii=False, indent=2)+"\n")
    draw(out)
    hashes = {str(path.relative_to(out)): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in [out/"rain-vessels.wav",out/"events.csv",out/"weather.csv",out/"performance.json",out/"score.svg",
                           *(stem_dir/f"{key}.flac" for key in stems)]}
    manifest = dict(seed=seed, sample_rate=rate, frames=frames, drops=len(records), common_gain=gain, sha256=hashes)
    (out/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    return manifest


def render(scene, seed, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    # Build a complete take before replacing any previously published tracks.
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".rain-render-") as tmp:
        stage = Path(tmp)
        manifest = write_performance(scene, seed, stage)
        out.mkdir(exist_ok=True)
        prior_manifest = out / "manifest.json"
        old_stems = set()
        if prior_manifest.exists():
            prior = json.loads(prior_manifest.read_text())
            old_stems = {path for path in prior.get("sha256", {})
                         if re.fullmatch(r"stems/[a-z][a-z0-9_-]{0,23}\.flac", path)}
        for name in manifest["sha256"]:
            target = out/name
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(stage/name, target)
        for obsolete in old_stems - set(manifest["sha256"]):
            (out/obsolete).unlink(missing_ok=True)
        os.replace(stage/"manifest.json", prior_manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=BASE/"scene.json")
    parser.add_argument("--seed", type=int, help="override the recipe seed")
    parser.add_argument("--out", type=Path, default=BASE/"edition")
    args = parser.parse_args()
    try:
        scene = json.loads(args.scene.read_text(encoding="utf-8"))
        manifest = render(scene, scene["seed"] if args.seed is None else args.seed, args.out)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as err:
        parser.exit(2, f"render error: {err}\n")
    print(f"{manifest['drops']} drops, {manifest['frames']} stereo frames; master in {args.out}")


if __name__ == "__main__":
    main()
