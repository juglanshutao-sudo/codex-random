"""V0 experiment on the published 300-dpi Duo-Art 5696 scan."""
import argparse
import itertools
from PIL import Image

CENTERS = [31, 96, 129, 263, 361, 428, 494]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    args = parser.parse_args()
    with Image.open(args.image) as source:
        scan = source.convert("L")
    total = 0
    for y in CENTERS:
        signal = [scan.getpixel((x, y)) < 80 for x in range(scan.width)]
        starts = []
        for dark, group in itertools.groupby(enumerate(signal), key=lambda item: item[1]):
            rows = list(group)
            if dark:
                starts.append((rows[0][0], rows[-1][0] + 1))
        print(f"y={y:3} note spans = {starts}")
        total += len(starts)
    print(f"Detected {total} runs; published reference: 14 notes.")
    raise SystemExit(total != 14)
