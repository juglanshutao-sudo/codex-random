"""Rebuild the two distributed grayscale PNGs from installed package resources."""
from importlib.util import find_spec
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).parent / 'examples'

if __name__ == '__main__':
    for package, resource, name, box in [
        ('sklearn', 'datasets/images/china.jpg', 'architecture.png', (240, 180)),
        ('matplotlib', 'mpl-data/sample_data/grace_hopper.jpg', 'portrait.png', (110, 128)),
    ]:
        source = Path(find_spec(package).origin).parent / resource
        with Image.open(source) as photo:
            gray = photo.convert('L')
            gray.thumbnail(box, Image.Resampling.LANCZOS)
            gray.save(ROOT / name)
