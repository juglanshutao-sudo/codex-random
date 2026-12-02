"""Generate original miniature test-chart photographs with camera-style metadata."""
from datetime import datetime, timedelta
from pathlib import Path
import argparse
from PIL import Image, ImageDraw, TiffImagePlugin

R = TiffImagePlugin.IFDRational
BASE = datetime(2025, 11, 18, 8, 59, 58)


def capture(path, serial, offset, bias, *, subsec=None, number=None, shutter=None, iso=100, aperture=4, fmt="JPEG"):
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (96, 64))
    pen = ImageDraw.Draw(image)
    for i in range(12):
        value = min(254, round((i + 1) * 12 * 2 ** (bias or 0)))
        pen.rectangle((i * 8, 0, i * 8 + 7, 63), fill=(value, value, value))
    exif = Image.Exif()
    exif[271], exif[272] = "Bench", "Atlas"
    inner = {36867: (BASE + timedelta(seconds=offset)).strftime("%Y:%m:%d %H:%M:%S")}
    if serial is not None:
        inner[42033] = serial
    if bias is not None:
        inner[37380] = R(bias, 1)
    if subsec is not None:
        inner[37521] = subsec
    if number is not None:
        inner[37393] = number
    if shutter is not None:
        inner.update({33434: R(1, shutter), 33437: R(aperture, 1), 34855: iso})
    exif[34665] = inner
    image.save(path, format=fmt, exif=exif.tobytes())


def demo(root):
    # Filenames deliberately do not convey capture sequence.
    for name, serial, offset, bias in [
        ("Z7", "A-771", 0, -2), ("Z9", "A-771", 1, 0), ("Z1", "A-771", 2, 2),
        ("Z8", "B-228", 0, -2), ("Z3", "B-228", 1, 2),
        ("Z5", "A-771", 12, -2), ("Z6", "A-771", 13, 0),
        ("Z2", "A-771", 14, 0), ("Z4", "A-771", 15, 2),
    ]:
        capture(root / (name + ".jpg"), serial, offset, bias)
    for i, shutter in enumerate((1600, 400, 100)):
        capture(root / f"meter-{i}.tif", "C-105", 20 + i, None, shutter=shutter, fmt="TIFF")
    for i, bias in enumerate((-2, 0, 2)):
        capture(root / f"tie-{i}.jpg", "B-228", 30, bias)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--conflict", action="store_true", help="make a tagged but fixed-exposure three-frame example")
    args = parser.parse_args()
    if args.conflict:
        for i, bias in enumerate((-2, 0, 2)):
            capture(args.directory / f"fixed-{i}.jpg", "D-204", i, bias, shutter=400)
    else:
        demo(args.directory)
