"""Reopen the exported PPM and compare every RGB byte with three PCX readers."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, __version__ as pillow_version

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pcxproof import PCX


def output(args):
    return subprocess.run(args, check=True, capture_output=True).stdout


def main():
    results = []
    for path in sorted((ROOT / 'samples').glob('*.pcx')):
        image = PCX.open(path)
        with tempfile.TemporaryDirectory(prefix='pcx-plane-proof-') as scratch:
            exported = Path(scratch) / 'reopened.ppm'
            image.export_ppm(exported)
            with Image.open(exported) as ppm:
                assert ppm.size == (image.width, image.height)
                result = ppm.convert('RGB').tobytes()
        with Image.open(path) as source:
            pillow = source.convert('RGB').tobytes()
        ffmpeg = output(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(path), '-frames:v', '1',
                         '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-threads', '1', 'pipe:1'])
        magick = output(['magick', str(path), '-depth', '8', 'rgb:-'])
        matches = {name: sum(a != b for a, b in zip(result, other)) + abs(len(result) - len(other))
                   for name, other in [('pillow', pillow), ('ffmpeg', ffmpeg), ('magick', magick)]}
        # ImageMagick 7.1.1-43 renders pil184 in opposite monochrome polarity.
        # Permit exact polarity reversal only for this pinned source and report all differing bytes.
        reversed_polarity = (path.name == 'pil184.pcx'
                             and sha256(path.read_bytes()).hexdigest() == '5a735c011ef048bda09f51f91cd5b994713b074eb10a433192918aa8c7b02352'
                             and len(result) == len(magick) and all(a + b == 255 for a, b in zip(result, magick)))
        passed = matches['pillow'] == matches['ffmpeg'] == 0 and (matches['magick'] == 0 or reversed_polarity)
        results.append(dict(file=path.name, comparison_passed=passed, magick_exact_polarity_reversal=reversed_polarity, bytes=len(result), rgb_sha256=sha256(result).hexdigest(),
                            input_sha256=sha256(path.read_bytes()).hexdigest(), different_channel_bytes=matches))
    print(json.dumps({'pillow': pillow_version, 'ffmpeg': output(['ffmpeg','-version']).decode().splitlines()[0],
                      'magick': output(['magick','-version']).decode().splitlines()[0], 'results': results},
                     indent=2))
    return int(not all(item['comparison_passed'] for item in results))


if __name__ == '__main__':
    raise SystemExit(main())
