"""Small experiment preceding the atlas implementation. Run with python evidence/v0_probe.py."""
from io import BytesIO
import json

import PIL
from PIL import Image

canvases = []
for x in [1, 1, 3]:
    frame = Image.new("RGBA", (6, 3))
    frame.putpixel((x, 1), (243, 196, 96, 121))
    canvases.append(frame)
buffer = BytesIO()
canvases[0].save(buffer, "PNG", save_all=True, append_images=canvases[1:], duration=[41, 62, 89], loop=0)
buffer.seek(0)
animation = Image.open(buffer)
delays = []
for i in range(animation.n_frames):
    animation.seek(i)
    delays.append(animation.info["duration"])
boxes = [im.getchannel("A").getbbox() for im in canvases]
print(json.dumps(dict(pillow=PIL.__version__, source_frames=3, pillow_apng_frames=animation.n_frames,
                      source_ms=[41,62,89], pillow_ms=delays, alpha_boxes=boxes,
                      unique_crops=len({im.crop(b).tobytes() for im, b in zip(canvases,boxes)})), indent=2))
