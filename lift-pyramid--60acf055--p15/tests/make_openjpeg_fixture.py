"""Optional independent fixture generation using Pillow with the OpenJPEG codec."""
import argparse
import io
import json
from pathlib import Path
from PIL import Image, features


def extract(width, height, depth):
    # Moderate contrast keeps all test LL values within an unsigned 8-bit display.
    raster = bytes(64+((19*x + 23*y + 7*x*y + (x^y)**2) % 121)
                   for y in range(height) for x in range(width))
    source = Image.frombytes('L',(width,height),raster)
    encoded = io.BytesIO()
    source.save(encoded,format='JPEG2000',num_resolutions=depth+1,irreversible=False)
    codestream = encoded.getvalue()
    decoded = []
    for scale in range(depth+1):
        with Image.open(io.BytesIO(codestream)) as image:
            image.reduce = scale
            value = image.tobytes()
            w, h = image.size
            decoded.append([list(value[i*w:(i+1)*w]) for i in range(h)])
    if bytes(v for row in decoded[0] for v in row) != raster:
        raise ValueError('OpenJPEG full-resolution image differs from generated source')
    return {'source':decoded[0], 'approximations':decoded[1:]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    target = p.parse_args().output
    cases = [extract(*shape) for shape in [(16,12,2),(15,15,2),(5,7,1)]]
    with target.open('x',encoding='utf-8') as f:
        json.dump(cases, f, separators=(',',':'))
        f.write('\n')
    print('OpenJPEG',features.version_codec('jpg_2000'), 'Pillow',Image.__version__)
    print('3 full-resolution images and 5 reduced-resolution matrices written.')


if __name__ == '__main__':
    main()
