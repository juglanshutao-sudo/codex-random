"""Rebuild the B/8-only V0 in a temporary directory and rasterize three axes."""
import hashlib, sys
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageFont, ImageDraw
import numpy as np
from scipy.ndimage import label

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from build import build

DRAWINGS = {
 'B':(108,['17,0 17,130','17,122 *65,122 83,106 83,83 64,66 17,66','17,66 67,66 87,47 87,25 69,8 *17,8']),
 '8':(110,['32,66 16,82 16,105 33,122 *73,122 90,105 90,82 73,66 32,66','32,66 73,66 92,48 92,25 75,8 *31,8 14,25 14,48 32,66'])
}
with TemporaryDirectory(dir=ROOT/'evidence') as d:
    base=Path(d)
    for name in ('masters','fonts'): (base/name).mkdir()
    font=build(DRAWINGS,base)
    plate=Image.new('L',(470,180),255)
    for i,v in enumerate([0,45,100]):
        face=ImageFont.truetype(BytesIO(font.read_bytes()),110)
        face.set_variation_by_axes([v])
        tile=Image.new('L',(155,130),255)
        ImageDraw.Draw(tile).text((0,5),'B8',font=face,fill=0)
        white,regions=label(np.asarray(tile)>128)
        print(f'APER={v} foreground={(np.asarray(tile)<128).sum()} white_regions={regions} raster={hashlib.sha256(tile.tobytes()).hexdigest()[:12]}')
        assert regions==1, 'Counter traps in B or 8'
        plate.paste(tile,(i*155,0))
        ImageDraw.Draw(plate).text((i*155+15,140),f'APER {v}', fill=0)
    plate.save(ROOT/'evidence'/'v0-b8.png')
