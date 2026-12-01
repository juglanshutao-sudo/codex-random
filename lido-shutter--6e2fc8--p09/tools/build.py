"""Build self-contained preview assets and four A4 print sheets."""
import io
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from artwork import H, W, SCENES, svg

ROOT = Path(__file__).resolve().parents[1]
STRIP = 4
PHASES = 4
WIDTH = 180
HEIGHT = WIDTH * H / W
LEFT, TOP = 15, 60
SLOT = WIDTH * STRIP / W

def frames(scene, directory):
    output = []
    for phase in range(PHASES):
        source = directory / f'frame-{scene}-{phase}.svg'
        source.write_text(svg(scene, phase), encoding='utf-8')
        target = source.with_suffix('.png')
        subprocess.run(['inkscape', str(source), '--export-filename', str(target)],
                       env={**os.environ, 'XDG_CACHE_HOME':str(directory)}, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        with Image.open(target) as im:
            output.append(im.convert('RGB'))
    return output

def weave(images):
    plate = Image.new('RGB', (W,H))
    for start in range(0,W,STRIP):
        box=(start,0,start+STRIP,H)
        plate.paste(images[(start//STRIP)%len(images)].crop(box),box)
    return plate

def page(c, index, title, instructions):
    def txt(x,y,content,size=10,font='Helvetica',colour='#152d43'):
        c.setFillColor(colour)
        c.setFont(font,size)
        c.drawString(x*mm,A4[1]-y*mm,content)
    def bar(x,y,u,v,width=.24):
        c.setStrokeColor('black')
        c.setLineWidth(width*mm)
        c.line(x*mm,A4[1]-y*mm,u*mm,A4[1]-v*mm)
    txt(15,18,'NIGHT SWIM PRESS    /    OPTICAL EDITIONS',9,'Helvetica-Bold')
    txt(15,34,title,27,'Times-Bold')
    txt(15,42,index,10)
    for x in (LEFT-6,LEFT+WIDTH+6):
        for y in (TOP-8,TOP+HEIGHT+7):
            bar(x-2.2,y,x+2.2,y)
            bar(x,y-2.2,x,y+2.2)
    if 'PAPER' in index:
        for x in (LEFT,LEFT+WIDTH-24):
            for j,label in enumerate('ABCD'):
                for y in (TOP-9.6,TOP+HEIGHT+11.8):
                    txt(x+2.1+j*6,y,label,7,'Helvetica-Bold')
        txt(70,TOP-9,'TOP    /    PHASE WITNESSES',8,'Helvetica-Bold')
        txt(68,TOP+HEIGHT+12,'BOTTOM    /    PHASE WITNESSES',8,'Helvetica-Bold')
    txt(15,190,'ASSEMBLY',10,'Helvetica-Bold')
    for j,s in enumerate(instructions):txt(15,199+j*5.4,s)
    txt(15,225,'REGISTRATION',10,'Helvetica-Bold')
    txt(15,231,'All four bright letters should match. Split letters: nudge the film. Top and bottom differ: straighten.',9)
    txt(15,236,'Left and right differ: compare both 50 mm rulers, then reprint at the same scale.',9)
    txt(15,244,'OUTPUT CHECK',10,'Helvetica-Bold')
    txt(15,250,'Horizontal reference 50 mm. Vertical reference 20 mm. Check both sheets at actual size.',9)
    bar(15,256,65,256,.34)
    for x in range(15,66,5):bar(x,254.5,x,257.5)
    bar(187,240,187,260,.34);bar(185.5,240,188.5,240);bar(185.5,260,188.5,260)
    txt(15,277,'AFTER THE LIDO    /    Four positions, one barrier',10,'Times-Italic')
    txt(178,277,'A4    '+index.split()[0],8)
    return bar,txt

def add_sheet(c, plate=None, scene=None):
    if plate is not None:
        slug,title,_=SCENES[scene]
        page(c,f'{scene+1:02}    /    PAPER BASE',title,[
            'Print this sheet on bright opaque paper. Print sheet 04 on clear printer-compatible film.',
            'Use A4 portrait, 100% / Actual size, same scale and orientation for both layers.',
            'At position A, match the four crosshairs. Keep the film flat. Slide it right in 0.75 mm steps.',
            'Read the two sets of A/B/C/D above the picture and the two below. Each set reports local alignment.'])
        c.drawImage(ImageReader(plate),LEFT*mm,A4[1]-(TOP+HEIGHT)*mm,WIDTH*mm,HEIGHT*mm)
        # Four independent gauges sit close to the actual artwork corners.
        for y in (TOP-8,TOP+HEIGHT+3):
            for x_start in (0, W-128):
                c.setFillColor('black')
                c.rect((LEFT+x_start*SLOT/STRIP)*mm,A4[1]-(y+4)*mm,24*mm,4*mm,fill=1,stroke=0)
                for x in range(x_start,x_start+128,STRIP):
                    group=(x-x_start)//32
                    exposed_phase=(x//STRIP)%PHASES
                    if group!=exposed_phase:
                        continue
                    c.setFillColor('white')
                    c.rect((LEFT+x*SLOT/STRIP)*mm,A4[1]-(y+4)*mm,SLOT*mm,4*mm,fill=1,stroke=0)
    else:
        page(c,'04    /    TRANSPARENT OVERLAY','The common shutter',[
            'Print on transparent film rated for your printer. The clear slots must remain unprinted.',
            'Keep the printed face up, the same way it left the printer. Do not mirror or fit to page.',
            'Trim outside the four crosshairs if desired. The black bars extend one pitch past both edges.',
            'Match the crosses to the paper base. Hold the base steady. Translate film right, without rotation.'])
        c.setFillColor('black')
        for x in range(-1,61):
            c.rect((LEFT+(x*4+1)*SLOT)*mm,A4[1]-(TOP+HEIGHT+7)*mm,
                   (3*SLOT)*mm,(HEIGHT+15)*mm,fill=1,stroke=0)
    c.showPage()

def main():
    (ROOT/'media').mkdir(exist_ok=True)
    (ROOT/'print').mkdir(exist_ok=True)
    pdf=canvas.Canvas(str(ROOT/'print'/'after-the-lido.pdf'),pagesize=A4,invariant=1,pageCompression=1)
    pdf.setTitle('After the Lido - three paper plates and a common shutter')
    with tempfile.TemporaryDirectory() as t:
        for scene,(slug,title,_) in enumerate(SCENES):
            originals=frames(scene,Path(t))
            proof=Image.new('RGB',(W,H*PHASES))
            changes=Image.new('L',(W,H),0)
            for phase,im in enumerate(originals):
                proof.paste(im,(0,H*phase))
                for plane in ImageChops.difference(originals[0],im).split():
                    changes=ImageChops.lighter(changes,plane)
            proof.save(ROOT/'media'/f'{slug}-proof.png',optimize=True)
            invariant=originals[0].convert('RGBA')
            invariant.putalpha(changes.point(lambda v: 0 if v else 255))
            invariant.save(ROOT/'media'/f'{slug}-shared.png',optimize=True)
            plate=weave(originals)
            plate.save(ROOT/'media'/f'{slug}-weave.png',optimize=True)
            originals[0].resize((240,130),Image.Resampling.LANCZOS).save(ROOT/'media'/f'{slug}-thumb.png')
            add_sheet(pdf,plate,scene)
    add_sheet(pdf)
    pdf.save()
    print('Built 3 interlaced plates, 3 full frame strips, 3 invariant layers, 3 thumbnails, and 4-page A4 PDF.')

if __name__=='__main__':
    main()
