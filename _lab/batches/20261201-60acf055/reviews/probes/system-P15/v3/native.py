import io
import json
import random
import subprocess
import sys
from pathlib import Path
from PIL import Image, features

snap = Path(sys.argv[1])
cli = [sys.executable, '-B', str(snap/'lift.py')]
def run(*args): subprocess.run(cli+list(map(str,args)),capture_output=True,check=True)

rng = random.Random(15162026)
points = 0
for w,h in [(32,24),(31,23),(24,32)]:
    raw = bytes(rng.randrange(91,153) for _ in range(w*h))
    name = f'{w}-{h}'
    Path(name+'.pgm').write_bytes(f'P5\n{w} {h}\n255\n'.encode()+raw)
    image = Image.frombytes('L',(w,h),raw)
    dest = io.BytesIO()
    image.save(dest,format='JPEG2000',irreversible=False,num_resolutions=4)
    run('encode',name+'.pgm',name+'.json','--axis-order','columns-first','--levels','3')
    print(name, 'column-first')
    for level in range(4):
        with Image.open(io.BytesIO(dest.getvalue())) as im:
            im.reduce=level
            raster=im.tobytes()
            native_size=im.size
        output=name+f'-{level}.json'
        run('decode',name+'.json',output,'--scale',str(level))
        pixels=json.loads(Path(output).read_text())
        assert native_size==(len(pixels[0]),len(pixels))
        assert bytes(v for row in pixels for v in row)==raster
        print(level,native_size,'all samples equal')
        if level:points+=len(raster)
print(points,'independent reduced samples; OpenJPEG',features.version_codec('jpg_2000'))
