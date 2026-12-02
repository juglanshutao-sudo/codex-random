"""Verify the packaged font, interpolation, FreeType rasterization and printed sheets."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, sys

import fitz
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont, features
import numpy as np
from scipy.ndimage import label

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from build import build
from alphabet import DRAWINGS

font = ROOT/'fonts/MeterType-Variable.ttf'
tt = TTFont(font)
cmap = tt.getBestCmap()
axis, = tt['fvar'].axes
assert (axis.axisTag,axis.minValue,axis.defaultValue,axis.maxValue)==('APER',0,45,100)
instances = [(tt['name'].getDebugName(i.subfamilyNameID),i.coordinates['APER']) for i in tt['fvar'].instances]
assert instances == [('Scribe',0),('Gauge',45),('Vent',100)]
print(f'{len(tt.getGlyphOrder())} glyphs, {len(cmap)} mapped codepoints. Named instances {instances}.')
required = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,:;!?-–—/()[]+=#%&'\"→←°"
assert set(map(ord,required)) <= set(cmap)
assert all(cmap[ord(c.lower())]==cmap[ord(c)] for c in required[:26])
base = tt['glyf']
for value, labelname in [(0,'Scribe'),(45,'Gauge'),(100,'Vent')]:
    master = TTFont(ROOT/f'masters/MeterType-{labelname}.ttf')
    inst = instantiateVariableFont(tt, {'APER':value}, inplace=False)
    for c in required:
        name=cmap[ord(c)]
        assert base[name].numberOfContours > 0 and base[name].endPtsOfContours==master['glyf'][name].endPtsOfContours
        assert inst['glyf'][name].coordinates==master['glyf'][name].coordinates, (value,c)
        assert inst['hmtx'][name]==master['hmtx'][name], (value,c)
print('Three locations match each editable master outline and metrics exactly.')
for value in (0,23,45,72,100):
    face=ImageFont.truetype(BytesIO(font.read_bytes()),180)
    face.set_variation_by_axes([value])
    mask=np.asarray(face.getmask('BAY 8 / OPEN'))
    assert mask.max()>200
    for char in DRAWINGS:
        img=Image.new('L',(260,250),255)
        ImageDraw.Draw(img).text((16,9),char,font=face,fill=0)
        _, count=label(np.asarray(img)>128)
        assert count==1,(char,value,count)
        if char in 'EFKX+':
            assert label(np.asarray(img)<128)[1] == 2, (char,value,'bridged cut')
    assert face.getlength('AV') < face.getlength('AV',features=['-kern'])
    assert face.getlength('OO') == face.getlength('OO',features=['-kern'])
    print(f'FreeType {features.version_module("freetype2")}, APER {value:3d}: sample raster {hashlib.sha256(mask.tobytes()).hexdigest()[:16]}, counter backgrounds connected.')
with TemporaryDirectory() as temp:
    temp=Path(temp)
    for d in ('masters','fonts'): (temp/d).mkdir()
    assert build(base=temp).read_bytes()==font.read_bytes()
print('Rebuilt binary matches the shipped TTF.')
with fitz.open(ROOT/'proofs/Meter-Type-Proofs.pdf') as doc:
    assert len(doc)==2
    for i,page in enumerate(doc):
        assert abs(page.rect.width-595.276)<.02 and abs(page.rect.height-841.89)<.02
        names=[font[3] for font in page.get_fonts() if font[2]=='TrueType']
        assert any('MeterTypeProof' in name for name in names)
        page.get_pixmap(matrix=fitz.Matrix(.95,.95)).save(ROOT/f'evidence/proof-{i+1}.png')
        print('A4 proof',i+1,'TrueType resources:',names)
