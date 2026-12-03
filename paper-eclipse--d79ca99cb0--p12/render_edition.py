"""Turn an exported plate into a PDF and GIF sampled from the rasterized PDF."""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

def render(folder):
    folder = folder.resolve()
    trace = json.loads((folder / "sampling.json").read_text())
    pdf = folder / "disc.pdf"
    subprocess.run(["inkscape", str(folder / "disc.svg"), "--export-type=pdf",
                    f"--export-filename={pdf}"], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        raster = Path(tmp) / "press"
        subprocess.run(["pdftoppm", "-singlefile", "-r", "240", "-png", str(pdf),
                        str(raster)], check=True)
        with Image.open(raster.with_suffix(".png")) as source:
            page = source.convert("RGB")
    n, fps = trace["frames"], trace["fps"]
    side, radius = trace["cell_size_mm"], trace["image_radius_mm"]
    cx, cy = trace["centre_mm"]
    sx, sy = page.width / 210, page.height / 297
    pixels = 240
    delta, left, top = side / pixels, -side / 2, -radius - side / 2
    frames = []
    for i in range(n):
        # Map each mirror-window pixel BACK to a point in the actual printed page.
        theta = math.tau * i / n
        c, s = math.cos(theta), math.sin(theta)
        affine = (-c*delta*sx, -s*delta*sx, (cx-c*left-s*top)*sx,
                  -s*delta*sy, c*delta*sy, (cy-s*left+c*top)*sy)
        frames.append(page.transform((pixels,pixels), Image.Transform.AFFINE, affine,
                                     resample=Image.Resampling.BICUBIC))
    holds = [10*(round((i+1)*100/fps) - round(i*100/fps)) for i in range(n)]
    frames[0].save(folder / "mirror.gif", save_all=True, append_images=frames[1:],
                   duration=holds, loop=0, disposal=2, optimize=False)
    print(f"PDF raster {page.width}×{page.height}; {n} centred mirror exposures; "
          f"GIF {pixels}×{pixels}, loop {sum(holds)} ms")
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="output directory of export.js")
    render(parser.parse_args().directory)
