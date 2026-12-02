"""Fabrication outputs, expressed in immutable physical coordinates."""
from dataclasses import dataclass
from pathlib import Path
import math
import xml.etree.ElementTree as ET

from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from artwork import parse_ink, svg_d
from geometry import number, unproject, visible


@dataclass
class Plate:
    face: object
    clip: tuple
    inks: list


def build(config, faces, eye, view, inks):
    frame = config['frame_mm']
    if not isinstance(frame, list) or len(frame) != 4:
        raise ValueError("frame_mm: [left, elevation_at_top, width, height]")
    x, z = [number(v, 'frame position') for v in frame[:2]]
    w, h = [number(v, 'frame size', 0.001) for v in frame[2:]]
    # Contain source in a centred frame; square source units remain square.
    scale = min(w / view[2], h / view[3])
    left, top = x + (w - scale*view[2])/2, -z + (h - scale*view[3])/2
    right, bottom = left + view[2]*scale, top + view[3]*scale
    plates = []
    for face, span in zip(faces, visible(faces, eye)):
        x0, y0 = unproject(face, eye, left, top)
        x1, y1 = unproject(face, eye, right, bottom)
        x0, y0 = min(face.width, max(0, x0)), min(span, max(0, y0))
        x1, y1 = min(face.width, max(0, x1)), min(span, max(0, y1))
        def local(px, py):
            return unproject(face, eye, left+(px-view[0])*scale, top+(py-view[1])*scale)
        fragments = []
        if x1 > x0 and y1 > y0:
            for ink in inks:
                converted = ink.mapped(local)
                # The Bézier control hull bounds the curve. Remove disjoint
                # shapes now; intersecting curves use an exact vector clip.
                pts = [pt for _, pp in converted.path for pt in pp]
                xs, ys = zip(*pts)
                if max(xs) > x0 and min(xs) < x1 and max(ys) > y0 and min(ys) < y1:
                    fragments.append(converted)
        plates.append(Plate(face, (x0, y0, x1-x0, y1-y0), fragments))
    return plates


def plate_svg(plate, path):
    f = plate.face
    x, y, w, h = plate.clip
    root = ET.Element('svg', xmlns='http://www.w3.org/2000/svg',
                      width=f'{f.width:g}mm', height=f'{f.rise:g}mm',
                      viewBox=f'0 0 {f.width} {f.rise}')
    ET.SubElement(root, 'title').text = f'Riser {f.index:02} • top left origin • actual size'
    clip = ET.SubElement(ET.SubElement(root, 'defs'), 'clipPath', id='printable')
    ET.SubElement(clip, 'rect', x=f'{x:.6f}', y=f'{y:.6f}', width=f'{w:.6f}', height=f'{h:.6f}')
    group = ET.SubElement(root, 'g', {'clip-path': 'url(#printable)'})
    for ink in plate.inks:
        ET.SubElement(group, 'path', d=svg_d(ink), fill=ink.color, attrib={'fill-rule': ink.rule})
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def read_plate(path, face):
    """Read the emitted geometry back off disk for forward-projection proof."""
    root = ET.parse(path).getroot()
    rect = root.find('.//{*}clipPath/{*}rect')
    clip = tuple(float(rect.attrib[k]) for k in ('x','y','width','height'))
    inks = [parse_ink(p.attrib['d'], p.attrib['fill'], p.attrib['fill-rule'])
            for p in root.findall('./{*}g/{*}path')]
    return Plate(face, clip, inks)


def draw_plate(c, plate):
    x,y,w,h = plate.clip
    if w <= 0 or h <= 0:
        return
    c.saveState()
    clip = c.beginPath()
    clip.rect(x, y, w, h)
    c.clipPath(clip, stroke=0)
    for ink in plate.inks:
        p = c.beginPath()
        for op, pts in ink.path:
            if op == 'M':
                p.moveTo(*pts[0])
            elif op == 'L':
                p.lineTo(*pts[0])
            elif op == 'C':
                p.curveTo(*pts[0], *pts[1], *pts[2])
            else:
                p.close()
        c.setFillColor(HexColor(ink.color))
        c.drawPath(p, fill=1, stroke=0, fillMode=int(ink.rule == 'nonzero'))
    c.restoreState()


def roll_pdf(plates, path):
    c = Canvas(str(path), invariant=1, pageCompression=1)
    c.setTitle('Riser Type | 1:1 print plates, bottom to top')
    for plate in plates:
        f = plate.face
        c.setPageSize((f.width*mm, f.rise*mm))
        c.transform(mm, 0, 0, -mm, 0, f.rise*mm)
        draw_plate(c, plate)
        c.showPage()
    c.save()


# Landscape A4; overlap belongs to the right/bottom tile for registration.
TILE_W, TILE_H, OVERLAP = 275, 172, 8
def origins(length, area):
    return [i*(area-OVERLAP) for i in range(1+max(0, math.ceil((length-area)/(area-OVERLAP))))]


def tile_pdf(plates, path):
    plan = [(plate, origins(plate.face.width, TILE_W), origins(plate.face.rise, TILE_H))
            for plate in plates]
    if sum(len(xs)*len(ys) for _, xs, ys in plan) > 10000:
        raise ValueError('A4 output exceeds 10000 sheets; use --roll-only')
    c = Canvas(str(path), pagesize=(297*mm,210*mm), invariant=1, pageCompression=1)
    c.setTitle('Riser Type | A4 landscape • print at 100%')
    records = []
    for plate, xs, ys in plan:
        f = plate.face
        for row, y in enumerate(ys, 1):
            for col, x in enumerate(xs, 1):
                w,h = min(TILE_W, f.width-x), min(TILE_H, f.rise-y)
                c.saveState()
                c.translate(11*mm, 188*mm)
                c.scale(mm, -mm)
                clip = c.beginPath()
                clip.rect(0,0,w,h)
                c.clipPath(clip, stroke=0)
                c.translate(-x,-y)
                draw_plate(c, plate)
                c.restoreState()
                c.saveState()
                c.translate(11*mm,188*mm)
                c.scale(mm,-mm)
                c.setLineWidth(.2)
                # Trim marks are outside the image and identify the whole tile.
                for px,dx in ((0,-1),(w,1)):
                    for py,dy in ((0,-1),(h,1)):
                        c.line(px+dx*.6,py,px+dx*3,py)
                        c.line(px,py+dy*.6,px,py+dy*3)
                for px in ([OVERLAP] if col>1 and w>=OVERLAP else []):
                    c.line(px,-3,px,0)
                for py in ([OVERLAP] if row>1 and h>=OVERLAP else []):
                    c.line(-3,py,0,py)
                c.restoreState()
                c.setFont('Helvetica-Bold',10)
                c.drawString(11*mm,198*mm,f'RISER {f.index:02}   /   ROW {row:02} OF {len(ys):02}   /   COL {col:02} OF {len(xs):02}    |    TOP')
                c.setFont('Helvetica',8)
                c.drawString(11*mm,8*mm,f'Actual size 100%    /    top-left offset ({x:g}, {y:g}) mm    /    {OVERLAP} mm overlap')
                c.setLineWidth(.2*mm)
                c.line(223*mm,8*mm,273*mm,8*mm)
                for mark in (223,273):
                    c.line(mark*mm,7*mm,mark*mm,9*mm)
                c.drawCentredString(248*mm,10*mm,'50 mm')
                c.showPage()
                records.append({'page':len(records)+1,'riser':f.index,'row':row,'column':col,
                                'offset_mm':[x,y],'tile_mm':[w,h]})
    c.save()
    return records
