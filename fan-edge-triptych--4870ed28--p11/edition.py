"""Print a continuous recto / edge / verso net and recover it from its PDF."""
import hashlib
import io
import json
import math
from pathlib import Path

from PIL import Image
import fitz
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from art import scene

WIDTH, DEPTH, SHEET_H = 132, 44, 210
SAMPLE = 20  # raster samples per mm across each narrow fold


def digest(image):
    return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def write_edition(directory, leaves=36, band=1., thickness=.8):
    if not 8 <= leaves <= 120:
        raise ValueError("Use 8 to 120 leaves.")
    if not .4 <= band <= 3 or not .3 <= thickness <= 2:
        raise ValueError("Band must be 0.4–3 mm and stock 0.3–2 mm.")
    if (leaves-1)*band > DEPTH-5:
        raise ValueError("Even a full fan needs 5 mm of overlap at the spine. Reduce band or leaves.")
    directory.mkdir(exist_ok=True,parents=True)
    front, edge = round(SAMPLE*band), round(SAMPLE*thickness)
    images = [scene(i).resize((1320,leaves*k),Image.Resampling.LANCZOS)
              for i,k in enumerate((front,edge,front))]
    plate = canvas.Canvas(str(directory/'leaves.pdf'),pagesize=landscape(A4),invariant=1)
    plate.setTitle('Tidal Station — a triple fore-edge print')
    plate.setAuthor('The Lark Laboratory / P11')
    spec = dict(leaves=leaves,band_mm=band,stock_mm=thickness,depth_mm=DEPTH,
                length_mm=WIDTH,face_rows=front,edge_rows=edge,
                target_rgb_sha256=[digest(im) for im in images],records=[])
    for index in range(leaves):
        slot=index%4
        x=11+143*(slot%2)
        y=10+96*(slot//2)
        total = 2*DEPTH+thickness
        if slot == 0:
            plate.setFillColor(HexColor('#314742'))
            plate.setFont('Helvetica',7)
            plate.drawString(11*mm,4.3*mm,'TIDAL STATION   /   Fold the two short ticks around the fore-edge.   /   100%')
            plate.drawRightString(286*mm,4.3*mm,f'PLATE  {1+index//4:02} / {math.ceil(leaves/4):02}')
        def line(ax,ay,bx,by):
            plate.line((x+ax)*mm,(SHEET_H-y-ay)*mm,(x+bx)*mm,(SHEET_H-y-by)*mm)
        for ex,sign in ((0,-1),(WIDTH,1)):
            plate.setStrokeColor(HexColor('#283331')); plate.setLineWidth(.45)
            for ey,toward in ((0,-1),(total,1)):
                line(ex+sign*.7,ey,ex+sign*2.6,ey)
                line(ex,ey+toward*.7,ex,ey+toward*2.6)
            # Colour and unequal lengths distinguish the pair even in grayscale.
            plate.setStrokeColor(HexColor('#a33b24')); plate.setLineWidth(.42)
            for ey,tick in ((DEPTH,4.4),(DEPTH+thickness,2.8)):
                line(ex+sign*.35,ey,ex+sign*tick,ey)
        plate.setStrokeColor(HexColor('#283331'))
        plate.setFont('Helvetica',6.5)
        plate.drawString((x+3)*mm,(SHEET_H-y-5)*mm,'HEAD   /   RECTO')
        plate.drawRightString((x+WIDTH-3)*mm,(SHEET_H-y-5)*mm,f'{index+1:03}   /   {leaves:03}')
        plate.drawString((x+3)*mm,(SHEET_H-y-total+4)*mm,'HEAD   /   VERSO')
        plate.drawRightString((x+WIDTH-3)*mm,(SHEET_H-y-total+4)*mm,f'{index+1:03}   /   {leaves:03}')
        if slot == 0:
            line(3,11,23,11)
            line(3,10,3,12); line(23,10,23,12)
            plate.setFont('Helvetica',5.5)
            plate.drawString((x+25)*mm,(SHEET_H-y-11.5)*mm,'20 mm')
        strip=Image.new('RGB',(1320,2*front+edge))
        offset=0
        for im,k in zip(images,(front,edge,front)):
            strip.paste(im.crop((0,index*k,1320,(index+1)*k)),(0,offset))
            offset+=k
        band_top=y+DEPTH-band
        height=2*band+thickness
        plate.drawImage(ImageReader(strip),x*mm,(SHEET_H-band_top-height)*mm,
                        width=WIDTH*mm,height=height*mm)
        spec['records'].append(dict(leaf=index+1,sheet=1+index//4,
                                    rect_mm=[x,band_top,x+WIDTH,band_top+height],
                                    rgb_sha256=digest(strip)))
        if slot==3 or index==leaves-1:
            plate.showPage()
    plate.save()
    (directory/'map.json').write_text(json.dumps(spec,indent=2)+'\n')
    return spec


def read_edition(directory):
    """Recover individual, located image objects, without opening the design masters."""
    spec=json.loads((directory/'map.json').read_text())
    records=sorted(spec['records'],key=lambda r:r['leaf'])
    if [r['leaf'] for r in records] != list(range(1,spec['leaves']+1)):
        raise ValueError('Nonconsecutive or duplicated leaf IDs')
    strips=[]
    with fitz.open(directory/'leaves.pdf') as pdf:
        infos={i+1:p.get_image_info(xrefs=True) for i,p in enumerate(pdf)}
        for rec in records:
            expect=[v*mm for v in rec['rect_mm']]
            matches=[im for im in infos[rec['sheet']]
                     if max(abs(a-b) for a,b in zip(expect,im['bbox']))<.06]
            if len(matches)!=1:
                raise ValueError(f"Cannot locate leaf {rec['leaf']} on its imposed sheet")
            raw=pdf.extract_image(matches[0]['xref'])['image']
            strip=Image.open(io.BytesIO(raw)).convert('RGB')
            if strip.size!=(1320,2*spec['face_rows']+spec['edge_rows']) or digest(strip)!=rec['rgb_sha256']:
                raise ValueError(f"Damaged band on leaf {rec['leaf']}")
            strips.append(strip)
    return spec,strips


def project(spec, strips, fan, angle=None, px_mm=10):
    """Orthographic section of an even staircase with the camera on the exposed side."""
    if not math.isfinite(fan) or abs(fan)>1:
        raise ValueError("Fan fraction must lie between -1 and +1.")
    if angle is None:
        angle=90*fan
    if not math.isfinite(angle) or abs(angle)>90 or fan*angle<0:
        raise ValueError("Choose an angle from -90 to 90 facing the exposed side.")
    theta=math.radians(abs(angle))
    face=spec['band_mm']*abs(fan)*math.sin(theta)
    edge=spec['stock_mm']*math.cos(theta)
    if (face+edge)*px_mm*len(strips)<.5:
        raise ValueError("This view projects the whole image to a line.")
    size=(round(spec['length_mm']*px_mm),max(1,round((face+edge)*len(strips)*px_mm)))
    result=Image.new('RGB',size)
    f,e=spec['face_rows'],spec['edge_rows']
    visible=f*abs(fan)
    bounds=((f-visible,f,face),(f,f+e,edge)) if fan>=0 else (
            (f,f+e,edge),(f+e,f+e+visible,face))
    for i,strip in enumerate(strips):
        pos=i*(face+edge)
        for segment,(a,b,mm_height) in enumerate(bounds):
            lo,hi=round(pos*px_mm),round((pos+mm_height)*px_mm)
            if hi>lo:
                # Isolate the printed face before filtering: an adjacent ink strip
                # behind the fold must never bleed into this camera projection.
                if (fan>=0 and segment==0) or (fan<0 and segment==1):
                    start,stop = (0,f) if fan>=0 else (f+e,2*f+e)
                else:
                    start,stop = f,f+e
                surface=strip.crop((0,start,strip.width,stop))
                projected=surface.resize((size[0],hi-lo),Image.Resampling.LANCZOS,
                                         box=(0,a-start,strip.width,b-start))
                result.paste(projected,(0,lo))
            pos+=mm_height
    return result


def verify(directory):
    spec,strips=read_edition(directory)
    f,e=spec['face_rows'],spec['edge_rows']
    result={}
    for j,(name,a,b) in enumerate((('recto',0,f),('edge',f,f+e),('verso',f+e,2*f+e))):
        im=Image.new('RGB',(1320,len(strips)*(b-a)))
        for i,strip in enumerate(strips):
            im.paste(strip.crop((0,a,1320,b)),(0,i*(b-a)))
        result[name]=digest(im)
        if result[name]!=spec['target_rgb_sha256'][j]:
            raise ValueError(f"{name} does not reconstruct the colour separation.")
    return result
