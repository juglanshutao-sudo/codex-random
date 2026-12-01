"""Re-render the shipped third impression and compare its two recomposed ink layers."""
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def main():
    folder = ROOT/"examples"/"fault-garden"
    with tempfile.TemporaryDirectory() as td:
        pngs = {}
        for name in ("plate-03", "film-03-key", "film-03-edge"):
            target = Path(td)/(name+".png")
            subprocess.run(["inkscape",str(folder/(name+".svg")),"--export-width=592",
                            "--export-filename="+str(target)], check=True)
            with Image.open(target) as img:
                pngs[name] = img.convert("RGBA")

        plate = pngs["plate-03"]
        combined = Image.new("RGB", plate.size, "#f5edda")
        for film, color in (("key","#252e30"), ("edge","#ab4a36")):
            combined.paste(color,(0,0,*plate.size),pngs["film-03-"+film].getchannel("A"))
        box = (100,220,490,539)
        observed = np.asarray(combined.crop(box), dtype=int)
        expected = np.asarray(plate.convert("RGB").crop(box), dtype=int)
        diff = abs(observed-expected)
        print(json.dumps({"pixels":int(diff.shape[0]*diff.shape[1]),
                          "mean_absolute_channel_error":float(diff.mean()),
                          "max_channel_error":int(diff.max())},indent=2))
        if diff.max() > 3:
            raise SystemExit("Raster mismatch exceeds reference renderer tolerance")


if __name__=="__main__":
    main()
