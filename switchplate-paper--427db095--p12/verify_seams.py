"""Read the actual four-page PDF. PyMuPDF and Pillow are verification-only deps."""
from math import cos, sin, radians, dist, ceil
from pathlib import Path
import json
import tempfile
import sys
import subprocess
import fitz
from PIL import Image, ImageDraw, ImageOps


# Independently specified fixture, paper viewports and KLE placement (all mm).
PPM = 10
MM = 72/25.4
PAPER = (14,47)
ORIGINS = [(0,-1),(172,-1),(0,197),(172,197)]
CX,CY = 177,202
ANGLE = radians(30)
CORNERS = [(CX+dx*cos(ANGLE)-dy*sin(ANGLE), CY+dx*sin(ANGLE)+dy*cos(ANGLE))
           for dx,dy in [(-7,-8),(7,-8),(7,8),(-7,8)]]


def ink(image, page, wx, wy):
    """Inspect the rendered paper at a world location, with the actual page clipping."""
    ox,oy = ORIGINS[page]
    if not (ox <= wx < ox+182 and oy <= wy < oy+208):
        return 255
    return image.getpixel((int((PAPER[0]+wx-ox)*PPM),int((PAPER[1]+wy-oy)*PPM)))


def evaluate(images, shift_fourth=0):
    samples = 0
    hits = [0]*4
    seen = [0]*4
    for i,a in enumerate(CORNERS):
        b = CORNERS[(i+1)%4]
        steps = ceil(dist(a,b)*4)
        for j in range(steps):
            fraction = (j+.5)/steps
            wx,wy = a[0]+(b[0]-a[0])*fraction, a[1]+(b[1]-a[1])*fraction
            covering = []
            for page,(x,y) in enumerate(ORIGINS):
                # Avoid subpixel antialiasing at the clipping border.
                if x+.15 < wx < x+182-.15 and y+.15 < wy < y+208-.15:
                    seen[page] += 1
                    shade = ink(images[page],page,wx+(shift_fourth if page==3 else 0),wy)
                    hits[page] += shade < 180
                    covering.append(shade < 180)
            assert covering
            samples += all(covering)
    return samples, hits, seen


def illustration(images, path):
    """Use the four PDF rasters to tile a 28 mm crop. Color marks identify source sheets."""
    span = 28*PPM
    tiles = []
    for page,img in enumerate(images):
        patch = Image.new('L',(span,span),255)
        for j in range(span):
            for i in range(span):
                patch.putpixel((i,j),ink(img,page,CX-14+(i+.5)/PPM,CY-14+(j+.5)/PPM))
        tiles.append(patch)
    whole = Image.new('RGB',(span,span),'white')
    for page,tile in enumerate(tiles):
        x = page%2*span//2
        y = page//2*span//2
        color = ('#16496a','#753655','#38582d','#805524')[page]
        box = (x,y,x+span//2,y+span//2)
        whole.paste(ImageOps.colorize(tile.crop(box),'black','white'),(x,y))
        ImageDraw.Draw(whole).text((4 if page%2==0 else span-12,
                                    4 if page<2 else span-17),str(page+1),fill=color)
    canvas = Image.new('RGB',(600,330),'white')
    d = ImageDraw.Draw(canvas)
    d.text((10,5),'ASSEMBLED / 28 mm',fill='#16333b')
    canvas.paste(whole,(10,30))
    d.text((308,5),'PRINTED PIECES / PAGES 1-4',fill='#16333b')
    for page,patch in enumerate(tiles):
        x,y=310+page%2*142,30+page//2*142
        canvas.paste(patch.resize((136,136)),(x,y))
        d.rectangle((x,y,x+135,y+135),outline='#abb7bb')
        d.text((x+3,y+3),str(page+1),fill='#16333b')
    canvas.save(path)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable,'-B','plate.py','examples/four-sheet.json',
                        '--pitch','20','--hole','14','16','--out',tmp],check=True)
        directory = Path(tmp)
        report = json.loads((directory/'report.json').read_text())
        with fitz.open(directory/'proof.pdf') as doc:
            assert len(doc)==len(report['sheets'])==4
            images = []
            for i,(page,sheet) in enumerate(zip(doc,report['sheets'])):
                assert sheet['clipped']==['K002'] and sheet['bounds_mm'][:2]==list(ORIGINS[i])
                assert sheet['full']==(['K001'] if i==0 else ['K003'] if i==3 else [])
                assert 'Apertures crossing sheet boundary: 1.' in page.get_text()
                pix = page.get_pixmap(matrix=fitz.Matrix(PPM/MM,PPM/MM),colorspace=fitz.csGRAY)
                images.append(Image.frombytes('L',(pix.width,pix.height),pix.samples))
        samples,hits,seen = evaluate(images)
        assert all(n==d and n>0 for n,d in zip(hits,seen)), (hits,seen)
        control,wrong,_ = evaluate(images,shift_fourth=1)
        assert wrong[3]/seen[3] < .5 and control < samples
        print(f'14 x 16 mm / 30 deg / four-sheet boundary: {samples} perimeter samples verified')
        print(f'Ink hits per sheet at 0.1 mm/pixel: {hits}; expected visible samples {seen}')
        print(f'Negative control: offset page 4 by 1 mm in x: {wrong[3]}/{seen[3]} hits')
        if len(sys.argv)>1:
            illustration(images,sys.argv[1])
if __name__=='__main__':
    main()
