"""Raster measurements for stroke crossings, islands, and spacing at the default cut."""
from pathlib import Path
from io import BytesIO
import argparse
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import label
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--plate',type=Path)
args=parser.parse_args()
font=ROOT/'fonts/MeterType-Variable.ttf'
characters='EFKX+&'
plate=Image.new('L',(742,185),255)
for value in [0,45,100]:
    f=ImageFont.truetype(BytesIO(font.read_bytes()),220)
    f.set_variation_by_axes([value])
    print('APER',value)
    for c in characters:
        tile=Image.new('L',(240,250),255)
        ImageDraw.Draw(tile).text((16,9),c,font=f,fill=0)
        ink=np.asarray(tile)<128
        print(f'  {c} ink components={label(ink)[1]}, paper components={label(~ink)[1]}')
    if value==45:
        d=ImageDraw.Draw(plate)
        small=ImageFont.truetype(BytesIO(font.read_bytes()),79)
        small.set_variation_by_axes([value])
        d.text((12,0),'E F K X + &',fill=0,font=small)
        d.text((12,90),'AV LT TA WA YO',fill=0,font=small)
        for pair in ('AV','LT','TA','WA','YO'):
            width=f.getlength(pair)
            delta=width-f.getlength(pair,features=['-kern'])
            print(f'  {pair} shaped advance={width:.2f}px, kern={delta:.2f}px at 220px/em')
if args.plate:
    plate.save(args.plate)
