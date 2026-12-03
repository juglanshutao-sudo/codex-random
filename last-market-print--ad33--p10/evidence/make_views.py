"""Reduced-size views and a native-pixel detail of the saved TIFF-free edition."""
from pathlib import Path
import fitz
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'evidence'
ED=ROOT/'edition'

def scaled(path,w):
    with Image.open(path) as img:
        return img.convert('RGB').resize((w,round(w*img.height/img.width)),Image.Resampling.LANCZOS)

def grid(files,width,dest):
    panels=[scaled(f,width) for f in files]
    h=panels[0].height
    result=Image.new('RGB',(2*width+12,2*h+12),'#faf6e9')
    for i,panel in enumerate(panels):
        result.paste(panel,((i%2)*(width+12),(i//2)*(h+12)))
    result.save(HERE/dest)

grid([ED/'impressions'/f'{i}.png' for i in range(1,5)],480,'four-pulls.png')
grid([ED/'proofs'/f'{i}.png' for i in range(1,5)],480,'four-proofs.png')
grid([ED/'impressions'/f'{i}.png' for i in (2,4,1,3)],320,'blind.png')
scaled(ED/'impressions'/'4.png',320).save(HERE/'small.png')
with Image.open(ED/'impressions'/'4.png') as full:
    full.crop((680,1080,1770,1670)).save(HERE/'native-detail.png')
with fitz.open(ED/'last-market.pdf') as pdf:
    page=pdf[0].get_pixmap()
    page.save(HERE/'printed-page.png')
