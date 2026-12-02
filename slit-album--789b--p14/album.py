"""Compile same-size still frames to a paper plate and a movable film plate."""
import argparse
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps, UnidentifiedImageError
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

PAGE = (210, 297)
TOP = 78

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def number(obj, key):
    try:
        value = Decimal(str(obj[key]))
        if not value.is_finite() or value <= 0 or value > 10000:
            raise ValueError
        return value
    except (KeyError, ValueError, InvalidOperation) as e:
        raise ValueError(f'{key} must be a positive finite number (at most 10000)') from e

def whole(value, label):
    if value != value.to_integral_value():
        raise ValueError(f'{label} must be an integer at this sampling density')
    return int(value)

def recipe(path):
    obj = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(obj, dict):
        raise ValueError('recipe must be a JSON object')
    title = obj.get('title')
    if not isinstance(title,str) or not 1 <= len(title) <= 36 or not title.isascii() or not title.isprintable() or not title.strip():
        raise ValueError('title needs 1 to 36 printable ASCII characters')
    names = obj.get('frames')
    if not isinstance(names,list) or not 2 <= len(names) <= 12 or not all(isinstance(s,str) and s for s in names):
        raise ValueError('frames needs 2 to 12 ordered PNG filenames')
    density = whole(number(obj,'pixels_per_mm'), 'pixels_per_mm')
    if not 2 <= density <= 24:
        raise ValueError('pixels_per_mm must be 2 through 24')
    width = number(obj,'width_mm')
    slit = number(obj,'slit_mm')
    w = whole(width*density,'width in pixels')
    s = whole(slit*density,'slit in pixels')
    pitch = slit*len(names)
    if width < 20 or width > 160 or width+2*pitch > 184 or w < 4*s*len(names):
        raise ValueError('window must be 20 to 160 mm wide, fit 4 periods and allow movement on A4')
    frames = []
    first_size = None
    for name in names:
        src = path.parent/name
        with Image.open(src) as raw:
            if raw.format != 'PNG' or getattr(raw,'n_frames',1) != 1:
                raise ValueError(f'{name}: use a single still PNG')
            if raw.width*raw.height > 24000000:
                raise ValueError(f'{name}: limit is 24 megapixels')
            oriented = ImageOps.exif_transpose(raw)
            if first_size is None:
                first_size = oriented.size
                h = max(1,round(w*oriented.height/oriented.width))
                if not 10 <= h/density <= 105:
                    raise ValueError('scaled height must be 10 to 105 mm')
            if oriented.size != first_size:
                raise ValueError(f'{name}: input size {oriented.size} differs from {first_size}')
            rgba = oriented.convert('RGBA')
            white = Image.new('RGB',rgba.size,'white')
            white.paste(rgba,mask=rgba.getchannel('A'))
            if white.size != (w,h):
                white = white.resize((w,h),Image.Resampling.LANCZOS)
            frames.append(white)
    return obj,frames,s,density

@contextmanager
def new_folder(target):
    if target.exists():
        raise ValueError(f'output already exists: {target}')
    target.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=target.parent,prefix='.slit-') as tmp:
        stage=Path(tmp)/'output'
        stage.mkdir()
        yield stage
        stage.rename(target)

def interlace(frames, slit):
    w,h = frames[0].size
    out = Image.new('RGB',(w,h))
    for band, left in enumerate(range(0,w,slit)):
        box = (left,0,min(w,left+slit),h)
        out.paste(frames[band%len(frames)].crop(box),box)
    return out

class Sheet:
    """Top-down millimetres on an A4 canvas."""
    def __init__(self, path):
        self.c = Canvas(str(path),pagesize=(210*mm,297*mm),invariant=1)
        self.c.setCreator('Slit Album')
    def text(self,x,y,word,size=9,font='Helvetica'):
        self.c.setFont(font,size)
        self.c.drawString(x*mm,(297-y)*mm,word)
    def line(self,x,y,x2,y2,weight=.18):
        self.c.setLineWidth(weight*mm)
        self.c.line(x*mm,(297-y)*mm,x2*mm,(297-y2)*mm)
    def box(self,x,y,w,h):
        self.c.rect(x*mm,(297-y-h)*mm,w*mm,h*mm,stroke=0,fill=1)
    def cross(self,x,y):
        self.line(x-2,y,x+2,y)
        self.line(x,y-2,x,y+2)
    def finish(self):
        self.c.showPage()
        self.c.save()

def plate(path, film, art, spec, slit, density):
    p = Sheet(path)
    n = len(spec['frames'])
    w,h = (v/density for v in art.size)
    s = slit/density
    period = n*s
    left=(210-w)/2
    center=105-period/2
    p.c.setTitle(f"{spec['title']} / {'Moving film' if film else 'Paper'}")
    p.text(19,22,'SLIT ALBUM     /     MOTION IN PRINT',9,'Helvetica-Bold')
    p.line(19,26,191,26)
    title_width = p.c.stringWidth(spec['title'], 'Helvetica-Bold', 22)
    title_size = min(22, 22 * 172 * mm / title_width)
    p.text(19,42,spec['title'],title_size,'Helvetica-Bold')
    p.text(19,51,'02   /   MOVING FILM' if film else '01   /   FIXED PAPER',10,'Helvetica-Bold')
    p.text(19,59,f'{w:g} x {h:g} mm     /     {n} frames     /     advance {s:g} mm to the right')
    if film:
        # Start and end outside the print so every horizontal displacement
        # from zero to a full period still covers both vertical edges.
        for band in range(-n, (art.width+slit-1)//slit+n, n):
            p.box(left+(band+1)*s,TOP,(n-1)*s,h)
    else:
        p.c.drawImage(ImageReader(art),left*mm,(297-TOP-h)*mm,width=w*mm,height=h*mm)
    for cx in (left+3,left+w-3):
        p.cross(cx,TOP-5)
        p.cross(cx,TOP+h+5)
    track=TOP+h+12
    if film:
        p.line(center-1.3,track-4,center,track-1)
        p.line(center+1.3,track-4,center,track-1)
        p.text(left,track+8,'FILM   /   Slide right  >',8,'Helvetica-Bold')
    else:
        p.line(center,track,center+period,track)
        for k in range(n+1):
            p.line(center+k*s,track,center+k*s,track+(2 if k in (0,n) else 1))
        p.text(center-1,track+6,'0',6)
        p.text(center+period+1,track+6,'cycle',6)
    y=223
    p.text(19,y,'ASSEMBLY',10,'Helvetica-Bold')
    lines = (['Use compatible clear film. Print on the coated side at Actual Size / 100%.',
              'Trim outside all four crosses and the pointer, keeping the full printed grid.',
              'Place ink against the paper if possible without reversing the pattern.',
              'Align all crosses at zero. Hold the sheets flat and slide horizontally.']
             if film else
             ['Print this sheet on white paper at Actual Size / 100%.',
              'Measure the calibration rule on both sheets. Each should read 50 mm.',
              'Align the film crosses. Keep rows parallel, then slide the film right.',
              f'Each {s:g} mm advances one pose. After {period:g} mm the sequence repeats.'])
    for i,word in enumerate(lines):
        p.text(19,y+7+i*5,word)
    p.line(19,266,69,266,.32)
    for i in range(11):
        p.line(19+i*5,266,19+i*5,266-(3 if i in (0,10) else 1))
    p.text(19,272,'50 mm  /  CHECK AFTER PRINTING',8)
    p.finish()

def build(spec_path,target):
    spec,frames,slit,density=recipe(spec_path)
    art=interlace(frames,slit)
    with new_folder(target) as dest:
        for name,film in [('paper.pdf',False),('film.pdf',True)]:
            plate(dest/name,film,art,spec,slit,density)
        manifest = {
            'edition':spec['title'],'page_mm':PAGE,'image_px':art.size,
            'window_top_left_mm':[(210-art.width/density)/2,TOP],
            'window_mm':[art.width/density,art.height/density],
            'advance_right_mm':slit/density,'cycle_mm':len(frames)*slit/density,
            'pixels_per_mm':density,'frames':[{'file':name,'sha256':sha(spec_path.parent/name)} for name in spec['frames']],
            'recipe_sha256':sha(spec_path),'pdf_sha256':{n:sha(dest/n) for n in ('paper.pdf','film.pdf')}}
        (dest/'edition.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'{target}: wrote A4 paper and film for {len(frames)} phases')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recipe',type=Path)
    parser.add_argument('output',type=Path,help='new edition directory')
    args=parser.parse_args()
    try:
        build(args.recipe,args.output)
    except (OSError,ValueError,UnidentifiedImageError,Image.DecompressionBombError) as error:
        parser.exit(2,f'slit-album: {error}\n')

if __name__=='__main__':
    main()
