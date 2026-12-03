"""从两份出版 PDF 检查分谱、正文行序、角色和实际墨迹。"""
import io
import json
import re
import subprocess
from pathlib import Path

import fitz
from PIL import Image

ROOT=Path(__file__).resolve().parent
ED=ROOT/'edition'
EVIDENCE=ROOT/'evidence'

def valid_roles(lines,roles):
    return len(lines)==16 and len(roles)==16 and set(roles)=={'甲','乙'} and roles[2]=='甲' and roles[13]=='乙'

def check_score():
    output=[]
    negative={}
    scores=json.loads((ROOT/'score.json').read_text())
    with fitz.open(ED/'last-laundry.pdf') as book, fitz.open(ED/'rehearsal.pdf') as score:
        assert len(score)==3
        for i,page in enumerate(score):
            assert page.rect==book[0].rect
            expected=book[i*2+2].get_text(clip=fitz.Rect(35,125,385,528)).splitlines()
            printed=subprocess.check_output(['pdftotext','-f',str(i+1),'-l',str(i+1),'-layout',str(ED/'rehearsal.pdf'),'-']).decode()
            found=re.findall(r'^\s*(\d{2})\s+([甲乙])\s+(\S+)\s*$',printed,re.M)
            assert len(found)==16
            ids,voices,verses=zip(*found)
            assert list(map(int,ids))==list(range(1,17)) and list(verses)==expected
            assert valid_roles(verses,voices)
            assert ''.join(voices)==''.join(scores[i]['voices'])
            assert '排练提示' in printed
            compact=re.sub(r'\s+','',printed)
            assert scores[i]['cue'] in compact
            dark=[]
            pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
            im=Image.frombytes('L',(pix.width,pix.height),pix.samples)
            pgm=subprocess.check_output(['/usr/bin/pdftoppm','-r','144','-gray','-f',str(i+1),'-l',str(i+1),'-singlefile',str(ED/'rehearsal.pdf')])
            alt=Image.open(io.BytesIO(pgm))
            for j in range(16):
                y=178+(j//4)*84+(j%4)*17.5
                box=(165,int(2*(y-13.5)),760,int(2*(y+2)))
                dark.append([sum(img.crop(box).histogram()[:160]) for img in (im,alt)])
            assert min(min(pair) for pair in dark)>180
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines',[]):
                    rect=fitz.Rect(line['bbox'])
                    assert 18<=rect.x0<=rect.x1<=page.rect.width-15 and 12<=rect.y0<=rect.y1<=page.rect.height-12
            page.get_pixmap(matrix=fitz.Matrix(1.6,1.6)).save(EVIDENCE/'blind'/f'score-{i+1:02}.png')
            output.append(dict(title=scores[i]['title'],lines=len(verses),roles=''.join(voices),casts=scores[i]['cast'],ink_pixels_mupdf_poppler=dark))
        fonts=[{'name':q[3],'embedded_bytes':len(score.extract_font(q[0])[3])} for q in score[0].get_fonts()]
        assert all(q['embedded_bytes']>2000 for q in fonts) and len(fonts)==2
        for label,altered in [('两句交接同属甲',list(voices[:13])+['甲']+list(voices[14:])),
                              ('去掉一句的声部',list(voices[:-1])),('误植第三种声部',['丙']+list(voices[1:]))]:
            assert not valid_roles(verses,altered)
            negative[label]='检出'
    (EVIDENCE/'rehearsal-check.json').write_text(json.dumps(dict(pages=output,fonts=fonts,negative_controls=negative),ensure_ascii=False,indent=2)+'\n')
    return output
