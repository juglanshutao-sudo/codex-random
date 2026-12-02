"""Decode both delivered loops, align sheet tiles, and check the compositing proof."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

from artwork import Poster
from mechanism import Score

ROOT = Path(__file__).resolve().parent
for name in ("pocket-weather", "night-fold"):
    out = ROOT/"evidence"/name
    meta = json.loads((out/"frames.json").read_text())
    score = Score.parse(json.loads((ROOT/"scores"/f"{name}.json").read_text()))
    frames = score.timeline()
    seconds = 0
    variants = set()
    max_mean = 0
    with Image.open(out/"loop.gif") as gif, Image.open(out/"contact.png") as sheet:
        assert gif.n_frames == meta["frame_count"] == len(frames)
        assert gif.size == (meta["width"],meta["height"]) and gif.info["loop"] == 0
        for i, item in enumerate(meta["frames"]):
            gif.seek(i)
            rgb = gif.convert("RGB")
            duration = gif.info["duration"]
            assert item["frame"] == i and item["phase"] == frames[i].phase
            assert (seconds,duration) == (item["time_ms"],item["duration_ms"])
            seconds += duration
            variants.add(hashlib.sha256(rgb.tobytes()).digest())
            if i in meta["contact_frames"]:
                index = meta["contact_frames"].index(i)
                x = 24+(index%5)*292
                y = 76+(index//5)*223
                tile = sheet.crop((x+1,y+1,x+281,y+187))
                expected = rgb.resize((282,188),Image.Resampling.LANCZOS).crop((1,1,281,187))
                max_mean = max(max_mean,*ImageStat.Stat(ImageChops.difference(tile,expected)).mean)
        assert seconds == meta["duration_ms"]
        assert len(variants) == len(frames) and max_mean < .15
        print(f"{name}: {gif.n_frames} distinct frames, {gif.width}x{gif.height}, {seconds}ms."
              f" {len(meta['contact_frames'])} matching contact frames; maximum channel mean error {max_mean:.4f}.")
src = ROOT/"scores"/"pocket-weather.json"
poster = Poster(Score.parse(json.loads(src.read_text())),768)
for file, expected in (("proof.png",poster.draw(poster.frames[52])),("type.png",poster.type_layer(poster.frames[52]))):
    with Image.open(ROOT/"evidence"/"frame-052"/file) as actual:
        assert actual.mode == expected.mode and actual.tobytes() == expected.tobytes()
        if file == "type.png":
            print("Frame 052 RGBA alpha bounding box",actual.getchannel("A").getbbox())
print("Saved proof and transparent layer reproduced pixel for pixel with installed fonts.")
