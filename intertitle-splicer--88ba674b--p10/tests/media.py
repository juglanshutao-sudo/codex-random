"""Decode every shipped poster and the six exposures of each VP9 loop."""
import hashlib
from pathlib import Path
import subprocess
from PIL import Image
root=Path(__file__).resolve().parents[1]/'assets'
for still in sorted(root.glob('*.webp')):
    with Image.open(still) as image:
        image.load();assert image.size==(840,386)
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(still.with_suffix('.webm')),'-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    stride=840*386*3
    assert len(raw)==stride*6
    exposures=len({hashlib.sha256(raw[i:i+stride]).digest() for i in range(0,len(raw),stride)})
    assert exposures>=2
    print(f'{still.stem}: poster 840x386, VP9 6 decoded frames, {exposures} distinct')
