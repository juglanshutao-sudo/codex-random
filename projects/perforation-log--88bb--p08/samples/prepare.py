"""Rebuild the bundled two geometry masks from the published 1915 roll scan."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageOps

URL = "https://pianoroll.sapp.org/images/resolution/300dpi-8bit.png"
DIGEST = "23dfbdda848b86dad35cc4b6f79db89cc5d000142eb4f379fa977cb973523412"

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scan", type=Path, help="use an already downloaded original")
    parser.add_argument("--with-original", action="store_true",
                        help="also keep the original grayscale and a one-strip calibration locally")
    args = parser.parse_args()
    if args.scan:
        data = args.scan.read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise SystemExit("Source SHA-256 differs; inspect the source before recalibrating.")
    with Image.open(io.BytesIO(data)) as source:
        mask = source.convert("L").point(lambda level: 0 if level <= 80 else 255)
    args.output.mkdir(parents=True, exist_ok=True)
    mask.crop((0, 0, 330, 558)).convert("1").save(args.output / "west.png")
    east = mask.crop((260, 0, 571, 558)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    ImageOps.invert(east).convert("1").save(args.output / "east-reverse.png")
    config = Path(__file__).with_name("roll.json").read_bytes()
    (args.output / "roll.json").write_bytes(config)
    if args.with_original:
        (args.output / "original-gray.png").write_bytes(data)
        original = json.loads(config)
        original["segments"] = [dict(id="original", image="original-gray.png", offset=0,
                                     direction="forward", polarity="dark")]
        (args.output / "original.json").write_text(json.dumps(original, indent=2)+"\n")
