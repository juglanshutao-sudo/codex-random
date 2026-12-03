"""Verify the physical plate sizes and actual calibration paths in exported bundles."""
from xml.etree import ElementTree
import fitz
from model import InputError

MM=72/25.4
TOLERANCE=.1


def check_page(page,kind):
    if abs(page.rect.width/MM-210)>=TOLERANCE or abs(page.rect.height/MM-297)>=TOLERANCE:
        raise InputError(f'{kind} 幅面应为 210 × 297 mm')
    for d in page.get_drawings():
        for it in d['items']:
            if it[0]=='l':
                p,q=it[1:3]
            elif it[0]=='re' and abs(it[1].height/MM)<.001:
                p,q=it[1].tl,it[1].tr
            else:
                continue
            if abs(p.x/MM-17)<TOLERANCE and abs(p.y/MM-244)<TOLERANCE and abs(q.y/MM-244)<TOLERANCE:
                length=(q.x-p.x)/MM
                if abs(length-50)<TOLERANCE:
                    return length
    raise InputError(f'{kind} 实际校尺偏离 50 mm 或已偏离定位点（允许误差 0.1 mm）')


def validate_print_pair(pdf,svg):
    raw=svg.read_bytes()
    try:
        root=ElementTree.fromstring(raw)
    except ElementTree.ParseError as e:
        raise InputError('定位 SVG 无效') from e
    if root.tag!='{http://www.w3.org/2000/svg}svg' or (root.get('width'),root.get('height'))!=('210mm','297mm'):
        raise InputError('定位 SVG 须明确给出 A4 毫米单位；旧包可从 score.json 重新 export 至新目录')
    with fitz.open(pdf) as doc:
        pdf_rule=check_page(doc[0],'PDF')
    with fitz.open(stream=raw,filetype='svg') as vector:
        with fitz.open(stream=vector.convert_to_pdf(),filetype='pdf') as svg_pdf:
            svg_rule=check_page(svg_pdf[0],'SVG')
    return pdf_rule,svg_rule
