"""Prepare the portrait PCX examples from the Matplotlib copy of NH 96919-KN."""
import argparse
from hashlib import sha256
from pathlib import Path
from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('jpeg', type=Path)
args = parser.parse_args()
assert sha256(args.jpeg.read_bytes()).hexdigest() == 'a8ca6d734765703b09728ab47fe59f473d93ae3967fc24c7c0288c3c7adb7130'
dest = Path(__file__).resolve().parents[1] / 'samples'
with Image.open(args.jpeg) as source:
    image = source.convert('RGB').resize((97, 114), Image.Resampling.LANCZOS)
image.save(dest / 'hopper-rgb.pcx')
image.quantize(colors=128).save(dest / 'hopper-index.pcx')
