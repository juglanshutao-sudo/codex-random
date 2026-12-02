"""Optional external-renderer oracle. Requires Inkscape 1.4 and Pillow 13."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET

from PIL import Image, ImageColor


def raster(path, tmp, dpi):
    out = tmp / (path.stem + '.png')
    subprocess.run(['inkscape', str(path), f'--export-dpi={dpi}', f'--export-filename={out}'],
                   check=True, capture_output=True)
    with Image.open(out) as opened:
        return opened.convert('RGB')


def compare(folder, seed, dpi):
    edition = json.loads((folder/'edition.json').read_text(encoding='utf8'))
    plate = next((p for p in edition['plates'] if p['seed'] == seed), None)
    if not plate or 'separations' not in plate:
        raise ValueError('edition needs --separate and the chosen seed')
    color_file = folder/plate['registration_proof']['file']
    stock = ImageColor.getrgb(ET.parse(color_file).find('.//{*}rect[@id="stock"]').get('fill'))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        ref = raster(color_file, tmp, dpi)
        # Leave out the slug, which contains fully overprinted registration targets.
        border = round(plate['registration_proof']['slug_mm'] * dpi/25.4)
        area = (border,border,ref.width-border,ref.height-border)
        ref = ref.crop(area)
        rasters, rgbs = [], []
        for ink in plate['separations']:
            rasters.append(raster(folder/ink['file'], tmp, dpi).convert('L').crop(area))
            rgbs.append(ImageColor.getrgb(ink['rgb']))
        delta = [[channel-stock[j] for j,channel in enumerate(rgb)] for rgb in rgbs]
        peaks, flat_count, any_error = 0, 0, 0
        squared = 0
        for pixel, *gray in zip(ref.get_flattened_data(), *(im.get_flattened_data() for im in rasters)):
            cover = [255-v for v in gray]
            simulated = [round(stock[j]+sum(c*d[j] for c,d in zip(cover,delta))/255) for j in range(3)]
            errors = [abs(v-u) for v,u in zip(pixel,simulated)]
            peaks = max(peaks,*errors)
            squared += sum(e*e for e in errors)
            if all(c in (0,255) for c in cover):
                flat_count += 1
                any_error += int(any(errors))
        n = ref.width*ref.height
        return dict(pixels=n, flat_pixels=flat_count, flat_pixel_mismatches=any_error,
                    max_channel_error=peaks, rms_channel_error=round((squared/(3*n))**.5,4))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('edition',type=Path)
    parser.add_argument('--seed',type=int,default=23)
    args = parser.parse_args()
    report = compare(args.edition, args.seed, 101.6)
    print(json.dumps(report,indent=2))
    if report['flat_pixel_mismatches'] or report['rms_channel_error'] > 1:
        raise SystemExit(1)
