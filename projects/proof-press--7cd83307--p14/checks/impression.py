"""Render the exported sheet, then compare each simulated pull to its proof."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageChops, ImageOps


def overlap(a, b):
    return round(ImageChops.darker(a, b).histogram()[255] / ImageChops.lighter(a, b).histogram()[255], 5)


def compare(edition):
    source = json.loads((edition / 'source.json').read_bytes())
    side = source.get('block_mm', 12)
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp, 'sheet.png')
        subprocess.run(['inkscape', str(edition / 'block-faces.svg'),
                        '--export-width=2100', f'--export-filename={png}'], check=True)
        with Image.open(png) as image:
            # At 10 px/mm both square origins and the right endpoint are integral.
            binary = image.convert('L').point(lambda k: 255 if k < 128 else 0)
    scores = []
    for i, tile in enumerate(source['tiles']):
        x, y = 15 + 60 * (i % 3), 65 + 43 * (i // 3)
        top = round((y + 18 - side / 2) * 10)
        def square(center):
            left = round((x + center - side / 2) * 10)
            return binary.crop((left, top, left + side * 10, top + side * 10))
        target, carved = square(14), square(44)
        scores.append({'glyph': tile['glyph'], 'forward_master_iou': overlap(target, ImageOps.mirror(target)),
                       'block_face_iou': overlap(target, ImageOps.mirror(carved))})
    return {'edition': source['title'], 'block_mm': side, 'ink_threshold': 128, 'pixels_per_mm': 10, 'blocks': scores}


if __name__ == '__main__':
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument('editions', nargs='+', type=Path)
    print(json.dumps([compare(p) for p in app.parse_args().editions], indent=2))
