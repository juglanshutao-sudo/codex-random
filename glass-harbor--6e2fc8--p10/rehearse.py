"""Print a rehearsal passage with selected glass parts and original mix gain."""
import argparse
from pathlib import Path
import os
import tempfile

import numpy as np

from render import ROOT, RATE, bounded, encode, load, master_gain, mix
from publish import INDEX, manifest


def rehearse(album, events, scene_id, voices, start, end, dest):
    scenes = {s["id"]: s for s in album["scenes"]}
    if scene_id not in scenes:
        raise ValueError("unknown scene; choose " + ", ".join(scenes))
    scene = scenes[scene_id]
    if not set(voices) <= set(album["voices"]) or len(set(voices)) != len(voices) or not voices:
        raise ValueError("choose one or more unique voices from keel,rail,lamp")
    start = bounded(start, 0, scene["seconds"], "from")
    end = bounded(end, 0, scene["seconds"], "to")
    if end - start < .05:
        raise ValueError("the passage must span at least 0.05 seconds")
    if dest.suffix.lower() != ".wav":
        raise ValueError("the output filename must end in .wav")
    if dest.is_symlink() or dest.exists():
        raise ValueError(f"take already exists: {dest}; choose a fresh WAV filename")
    index = dest.parent / INDEX
    if index.exists() and dest.name in manifest(index):
        raise ValueError("choose a filename outside the managed master set")
    scene_events = sorted((e for e in events if e["scene"] == scene_id), key=lambda e: e["start_s"])
    full = mix(scene, scene_events, album)
    gain = master_gain(full)
    chosen = [e for e in scene_events if e["voice"] in voices]
    data = full if len(chosen) == len(scene_events) else mix(scene, chosen, album)
    take = data[round(start * RATE):round(end * RATE)].copy()
    # Keep tails from gestures that began before the requested window.
    ramp = min(len(take) // 2, round(.012 * RATE))
    fade = np.linspace(0, 1, ramp)[:, None]
    take[:ramp] *= fade
    take[-ramp:] *= fade[::-1]
    if np.max(abs(take)) * gain >= 1:
        raise ValueError("the isolated parts exceed PCM headroom with original mix gain")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as d:
        temp = Path(d) / "take.wav"
        peak = encode(temp, take, gain)
        os.link(temp, dest)
    print(f"{dest.name}  {scene_id}  {start:g}–{end:g}s  {','.join(voices)}  {len(take)} frames  peak {peak:.4f}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scene")
    p.add_argument("--voices", default="keel,rail,lamp", help="comma-separated parts")
    p.add_argument("--from", dest="start", required=True, type=float)
    p.add_argument("--to", dest="end", required=True, type=float)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--album", type=Path, default=ROOT / "album.json")
    p.add_argument("--score", type=Path, default=ROOT / "score.csv")
    a = p.parse_args()
    try:
        album, events = load(a.album, a.score)
        rehearse(album, events, a.scene, a.voices.split(","), a.start, a.end, a.out)
    except (OSError, ValueError, KeyError, TypeError) as error:
        p.exit(2, f"rehearse: {error}\n")


if __name__ == "__main__":
    main()
