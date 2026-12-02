"""V0. Fail if signed bias or nested TIFF exposure cannot be recovered."""
from PIL import Image
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "examples" / "captures"
for name, tag, expected in [("Z7.jpg", 37380, -2), ("Z1.jpg", 37380, 2), ("meter-0.tif", 33434, 1/1600)]:
    with Image.open(root / name) as img:
        tags = img.getexif().get_ifd(34665)
        value = float(tags[tag])
        assert value == expected, (value, expected)
        print(name, img.format, tags[42033], tags[36867], tag, value)
