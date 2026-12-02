"""Calibrated proof sheet. PDF drawing coordinates below are millimetres."""
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen.canvas import Canvas

INK = '#113336'
GRAY = '#486469'
ACCENT = '#a33f2a'


def sheet_size(width, height):
    if max(width+24, height+62) > 5050:
        raise ValueError("纸张超出 PDF 常用物理尺寸范围")
    sizes = [(210,148,'A5 landscape'), (148,210,'A5 portrait'),
             (297,210,'A4 landscape'), (210,297,'A4 portrait'),
             (420,297,'A3 landscape'), (297,420,'A3 portrait')]
    return next((s for s in sizes if width+24 <= s[0] and height+62 <= s[1]),
                (max(210,width+24), max(148,height+62), 'custom'))


def proof(path, art, physical, title, seed, palette):
    aw, ah = physical['art_mm']
    pw, ph = physical['page_mm']
    x, y = (pw-aw)/2, (ph-ah)/2-2
    c = Canvas(str(path), pagesize=(pw*mm,ph*mm), invariant=1, pageCompression=1)
    c.setTitle(title)
    c.setAuthor('Stereofold')
    c.setFillColor(HexColor('#faf8f1'))
    c.rect(0,0,pw*mm,ph*mm,fill=1,stroke=0)

    def label(x, y, value, font, size, color=INK, right=False):
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        draw = c.drawRightString if right else c.drawString
        draw(x*mm,y*mm,value)

    def line(x1, y1, x2, y2, width=0.55, color=GRAY):
        c.setLineWidth(width)
        c.setStrokeColor(HexColor(color))
        c.line(x1*mm,y1*mm,x2*mm,y2*mm)

    margin = 10
    label(margin,ph-7,'STEREOFOLD  /  OPTICAL PRINTS', 'Courier-Bold', 7)
    label(pw-margin,ph-7,f'PLATE  /  {palette.upper()}', 'Courier', 7, right=True)
    line(margin,ph-9,pw-margin,ph-9)
    font = 'Times-BoldItalic'
    if any(ord(ch)>255 for ch in title):
        pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
        font = 'STSong-Light'
    size = min(25, (pw-2*margin)*mm / max(1,pdfmetrics.stringWidth(title,font,1)))
    label(margin,ph-19,title,font,size)
    gy = y+ah+4.4
    guide = physical['guide_separation_mm']
    c.setFillColor(HexColor(INK))
    for gx in (pw/2-guide/2,pw/2+guide/2):
        c.circle(gx*mm,gy*mm,1.1*mm,stroke=0,fill=1)
    c.drawImage(ImageReader(art.convert('RGB')), x*mm,y*mm,aw*mm,ah*mm)
    line(margin,23,pw-margin,23)
    label(margin,18,'PARALLEL VIEW', 'Courier-Bold', 7, ACCENT)
    label(margin,13,'Look through the page until the two dots form three.', 'Helvetica', 8)
    label(margin,8,f'100% scale  /  {physical["dpi"]:g} dpi  /  seed {seed}', 'Courier', 7, GRAY)
    rx = pw-margin-25
    label(pw-margin,18,'25 mm', 'Courier', 7, right=True)
    line(rx,12,rx+25,12)
    for tick in range(6):
        tx = rx+5*tick
        line(tx,12,tx,12+(2 if tick in (0,5) else 1))
    c.showPage()
    c.save()
