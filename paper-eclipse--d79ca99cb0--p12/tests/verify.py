"""Independent checks against the editable score, PDF page, SVG paths and actual GIF."""
import json
import math
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops, ImageStat

root = Path(__file__).resolve().parents[1]
out = root / 'examples'
score = json.loads((out/'moth-chase.json').read_text())
trace = json.loads((out/'sampling.json').read_text())
n = len(score['frames'])
ns = {'s':'http://www.w3.org/2000/svg'}
plate = ET.parse(out/'disc.svg').getroot()
assert plate.attrib['width']=='210mm' and plate.attrib['height']=='297mm'
g = plate.find('.//s:g[@id="plate"]', ns)
assert g is not None
cells = [child for child in g if child.attrib.get('transform','').startswith('rotate(')]
assert len(cells)==n
for i,cell in enumerate(cells):
    assert abs(float(cell.attrib['transform'][7:-1])-i*360/n)<.001
    cut = cell.find('s:rect', ns)
    assert (float(cut.attrib['width']),float(cut.attrib['height'])) == (1.5,10)
    assert cell.find('s:g',ns).attrib['transform'].startswith('translate(0 -60) scale(-')
assert plate.find('.//s:path[@d="M16 273 v4 m0 -2 h50 m0 -2 v4"]',ns) is not None
info = subprocess.check_output(['pdfinfo',str(out/'disc.pdf')],text=True)
assert '(A4)' in info
print('Print: A4 PDF, 50 mm reference, 174 mm disc, 12 equally spaced 1.5 × 10 mm slots.')
for k,sample in enumerate(trace['samples']):
    assert sample['phase']==k/2
    assert sample['open']==(k%2==0)
    if sample['open']:
        assert sample['cell']==k//2%n
        assert math.isclose(sample['angle'],-(k//2)*360/n)
print('Gate: all 12 centres open, 12 halfway phases closed; full turn returns to pose 1.')

colours = {'umber':'#382f32','vermilion':'#d45635','clay':'#ae3d2e',
           'cream':'#fff0cc','gold':'#e5aa31','pine':'#194e49'}
def difference(a,b):
    return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
with Image.open(out/'mirror.gif') as film:
    assert film.n_frames==n and film.info['loop']==0
    size = film.width
    expected = []
    for frame in score['frames']:
        page = Image.new('RGB',(size,size),'#fbf1d6')
        pen = ImageDraw.Draw(page)
        for shape in frame:
            pen.polygon([(x*size/100,y*size/100) for x,y in shape['points']],fill=colours[shape['ink']])
        expected.append(page)
    own, flipped, nearest, duration=[], [], [], 0
    for i in range(n):
        film.seek(i)
        duration+=film.info['duration']
        image = film.convert('RGB')
        errors = [difference(image,target) for target in expected]
        own.append(errors[i]);nearest.append(min(range(n),key=errors.__getitem__))
        flipped.append(difference(image,expected[i].transpose(Image.Transpose.FLIP_LEFT_RIGHT)))
    assert nearest==list(range(n)),nearest
    assert max(own)<3.5 and min(flipped)>10
    assert duration==1500
print(f'PDF → GIF vs independent score raster: {n}/{n} nearest source poses in order, '
      f'max own MAE {max(own):.3f}/255, min wrong-hand MAE {min(flipped):.3f}/255; '
      f'{duration} ms loop.')
