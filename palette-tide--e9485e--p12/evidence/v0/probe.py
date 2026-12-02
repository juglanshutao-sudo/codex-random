"""A two-band toy with deliberately held frames demonstrates GIF encoder behavior."""
import io
from math import lcm
from PIL import Image

base = Image.frombytes("P", (6, 1), bytes(range(6)))
colors = [(8, 12, 24), (255, 80, 60), (241, 195, 53), (13, 74, 93), (0, 190, 190), (194, 255, 233)]
frames = []
for tick in range(lcm(2*2, 3*2)):
    palette = colors.copy()
    for lo, hi, sign in ((1, 3, 1), (3, 6, -1)):
        for i in range(lo, hi):
            palette[i] = colors[lo+(i-lo-sign*(tick//2))%(hi-lo)]
    frame = base.copy()
    frame.putpalette(bytes(channel for rgb in palette for channel in rgb))
    frames.append(frame)
out = io.BytesIO()
frames[0].save(out, format="GIF", save_all=True, append_images=frames[1:], duration=40, loop=0)
out.seek(0)
dec = Image.open(out)
durations = []
for i in range(dec.n_frames):
    dec.seek(i)
    durations.append(dec.info["duration"])
print(f"ticks={len(frames)} index_rasters={len(set(f.tobytes() for f in frames))}")
print(f"Pillow GIF images={dec.n_frames} durations_ms={durations} total_ms={sum(durations)}")
