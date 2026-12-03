"""Make an adjustable two-face bench coupon and blank paper-observation sheets."""
import argparse
import csv
import json
from pathlib import Path

import fitz
import numpy as np
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from geometry import Stroke, centreline
from plates import make_pdf
from registration import contacts

WIDTHS=(1.5,2.0,2.8)
COLUMNS='ABC'
METRICS=('fresh_left','fresh_right','ten_min_left','ten_min_right')
SHEET_FIELDS=('paper_name','paper_measured_mm','face_card_mm','ridge_card_mm','tool_load','split_or_white','notes')


def coupon(source,offsets,axis):
    # Extract one actual bowl-foot fragment, preserving its proportions and light-catching turn.
    first=json.loads(source.read_text())['works'][0]
    foot=next(s for s in first['strokes'] if s['id']=='left-inner')
    original=centreline(foot)
    fragment=original[len(original)//3:2*len(original)//3].copy()
    fragment-=fragment.min(axis=0)
    fragment*=10.0/max(fragment[:,1])
    strokes=[]
    shifts={}
    keys=[]
    for col,offset in enumerate(offsets):
        for row,(sign,w) in enumerate((s,w) for s in (1,-1) for w in WIDTHS):
            label=f'{COLUMNS[col]}{row+1}'
            points=fragment+[12+52*col,7+19*row]
            strokes.append(Stroke(label,sign,w,points))
            shifts[label]=np.array([offset,0] if axis=='x' else [0,offset])
            keys.append((label,offset,'raised' if sign>0 else 'recessed',w))
    return strokes,shifts,keys,fragment


def record_pdf(path,offsets,passes,paper,axis,fragment):
    c=Canvas(str(path),pagesize=A4,pageCompression=1,invariant=1)
    c.setTitle('The Cloth Remembers | pressure and return')
    olive,muted=HexColor('#29382f'),HexColor('#718173')
    def label(x,y,text,font='Helvetica',size=8):
        c.setFillColor(olive)
        c.setFont(font,size)
        c.drawString(x*mm,(297-y)*mm,text)
    def line(x1,y1,x2,y2):
        c.line(x1*mm,(297-y1)*mm,x2*mm,(297-y2)*mm)
    for run,count in enumerate(passes,1):
        c.setStrokeColor(muted)
        c.setLineWidth(.2*mm)
        label(15,15,'THE CLOTH REMEMBERS     /     PRESS ROOM',size=9)
        label(15,31,'A bowl foot, under pressure','Times-Roman',22)
        pass_label='pass' if count==1 else 'passes'
        label(15,42,f'RECORD {run}   /   {count} {pass_label} on a fresh sheet.   Design paper {paper:.2f} mm.   Offset axis: {axis.upper()}.','Helvetica-Bold',9)
        label(15,53,'Paper / measured thickness ____________________   Face card / ridge card ___________________ mm')
        label(15,62,'Tool / mass or load ___________________________   Dwell per pass / date _______________________')
        label(15,73,'Keep the tool, load, dwell and lamp position fixed. Change only the number of passes.')
        label(15,80,'Count fully visible quarters (0-4) under LEFT and RIGHT light, both now and after ten minutes.')
        label(15,87,'Mark W for whitening or T for tear. Record incomplete or broken quarters as 0 for that quarter.')
        # Draw four equal arc-length quarters of the same centreline used on the die.
        length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(fragment,axis=0),axis=1))]
        q=np.linspace(0,length[-1],5)
        centers=np.stack([np.interp(q,length,fragment[:,i]) for i in (0,1)],axis=1)
        points=fragment*.9+[16,93]
        for a,b in zip(points[:-1],points[1:]):
            line(*a,*b)
        c.setFillColor(olive)
        for p in centers*.9+[16,93]:
            c.circle(p[0]*mm,(297-p[1])*mm,.43*mm,fill=1,stroke=0)
        label(49,99,'Five dots delimit the four quarters. The pressed paper has no dots.',size=8)
        for x,title in zip((15,30,53,86,104,124,145,166),
                           ('Cell','Bias mm','Width / face','Fresh L','Fresh R','10 min L','10 min R','W/T or notes')):
            label(x,115,title,'Helvetica-Bold',8)
        y=120
        for col,offset in enumerate(offsets):
            for row,(face,width) in enumerate((s,w) for s in ('up','down') for w in WIDTHS):
                line(15,y,195,y)
                label(15,y+5,f'{COLUMNS[col]}{row+1}',size=8)
                label(30,y+5,f'{offset:+.2f}',size=8)
                label(53,y+5,f'{width:.1f} / {face}',size=8)
                for x in (86,104,124,145,166):
                    line(x,y+5.4,x+11,y+5.4)
                y+=8
        label(15,278,'Columns A B C run left to right on the finished paper. Rows 1 through 6 run top to bottom.')
        label(15,285,'No paper response has been prefilled. Pair the sheet with a photo and the measured scale bars.')
        c.showPage()
    c.save()


def validate_scores(path):
    observed=0
    seen=set()
    with path.open() as f:
        for row in csv.DictReader(f):
            key=(row['pass_count'],row['cell'])
            if key in seen:
                raise ValueError(f'duplicate observation {key}')
            seen.add(key)
            values=[row[k].strip() for k in METRICS]
            if not any(values):
                continue
            if not all(v in {'0','1','2','3','4'} for v in values):
                raise ValueError(f'{key} needs four integer scores from 0 to 4')
            if not row['paper_name'].strip() or not row['tool_load'].strip():
                raise ValueError(f'{key} needs paper identification and tool/load')
            observed+=1
    return observed


def build(source,out,paper,offsets,passes,axis):
    if not .10<=paper<=.45 or not np.isfinite(offsets).all() or max(map(abs,offsets))>1:
        raise ValueError('Design thickness must be 0.10–0.45 mm and offsets within ±1 mm')
    if len(set(offsets))!=3 or len(set(passes))!=3 or any(p<1 or p>20 for p in passes):
        raise ValueError('Use three distinct offsets and three distinct pass counts from 1 to 20')
    out.mkdir(parents=True,exist_ok=True)
    strokes,shifts,keys,fragment=coupon(source,offsets,axis)
    info={'id':'05','english':'A bowl foot, under pressure'}
    path=out/'05-contact-faces.pdf'
    biases='  /  '.join(f'{c} {o:+.2f}' for c,o in zip(COLUMNS,offsets))
    caption=f'TRIAL    {axis.upper()} offset in mm:  {biases}.    Rows 1-3 raised, 4-6 recessed.'
    make_pdf(path,info,strokes,[168,128],paper,paper+.12,shifts,caption)
    record_pdf(out/'press-record.pdf',offsets,passes,paper,axis,fragment)
    template=out/'empty-readings.csv'
    with template.open('w') as f:
        writer=csv.writer(f)
        writer.writerow(['pass_count','cell','offset_axis','bias_mm','sign','width_mm',*METRICS,*SHEET_FIELDS])
        for count in passes:
            for key,offset,face,w in keys:
                writer.writerow([count,key,axis,offset,face,w,*['']*(len(METRICS)+len(SHEET_FIELDS))])
    if validate_scores(template)!=0:
        raise AssertionError('The physical run sheet must initially be empty')
    # Check the FINAL shifted lid against an individually generated zero-bias contact face.
    # Centre of area differences cancel any baseline asymmetry of the two curve widths.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as folder:
        control=Path(folder)/'control.pdf'
        make_pdf(control,info,strokes,[168,128],paper,paper+.12)
        with fitz.open(control) as base,fitz.open(path) as test,fitz.open(out/'press-record.pdf') as records:
            zero=contacts(base[1],True)
            shifted=contacts(test[1],True)
            bed=contacts(test[0],False)
            checks=[]
            for s,old,new,lower in zip(strokes,zero,shifted,bed):
                diff=np.array(new.centroid.coords[0])-old.centroid.coords[0]
                assert np.max(abs(diff-shifts[s.name]))<.001
                raised,socket=(lower,new) if s.sign>0 else (new,lower)
                checks.append([s.name,*np.round(diff,5),round(raised.difference(socket).area,6)])
            with (out/'digital-bias.csv').open('w') as f:
                writer=csv.writer(f)
                writer.writerow(['cell','realized_dx_mm','realized_dy_mm','digital_outside_mm2'])
                writer.writerows(checks)
            assert len(records)==3 and len(test)==2
            for i,page in enumerate(records):
                assert f'{passes[i]} pass' in page.get_text() and 'C6' in page.get_text()
                page.get_pixmap()
            print('18 final plate offsets measured; 3 blank record pages reopened; 0 physical observations.')


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source',type=Path,default=Path('input/nights.json'))
    cli.add_argument('--out',type=Path,default=Path('trial'))
    cli.add_argument('--paper',type=float,default=.20)
    cli.add_argument('--offsets',type=float,nargs=3,default=[0,.2,.4])
    cli.add_argument('--axis',choices=('x','y'),default='x')
    cli.add_argument('--passes',type=int,nargs=3,default=[1,2,4])
    cli.add_argument('--read',type=Path,help='Validate a copy of the CSV filled in after pressing')
    args=cli.parse_args()
    try:
        if args.read:
            print(f'{validate_scores(args.read)} complete observations')
        else:
            build(args.source,args.out,args.paper,args.offsets,args.passes,args.axis)
    except ValueError as exc:
        cli.error(str(exc))


if __name__=='__main__':
    main()
