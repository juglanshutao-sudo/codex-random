"""Test render verification on actual published A4, and independently inspect each story quadrant."""
from pathlib import Path
import sys
import json
import shutil
import tempfile
import subprocess
import fitz
from PIL import Image
h=Path(__file__).resolve().parent
p=h.parents[4]/'last-market-print--ad33--p10'
edition=p/'edition'
def verify(e):
    proc=subprocess.run([sys.executable,'-B',p/'print.py','verify','--out',e],capture_output=True,text=True)
    return {'code':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr}
r={'normal':verify(edition),'bays':[]}
assert r['normal']['code']==0
for stage in range(1,5):
    with Image.open(edition/'impressions'/f'{stage}.png') as im:
        row=[]
        for i in range(4):
            x=int((0.036+i*0.242)*im.width)
            area=im.crop((x,int(im.height*.64),x+int(im.width*.18),int(im.height*.87)))
            counts=area.getcolors(10)
            row.append(len(counts))
        assert [n>1 for n in row]==[i<stage for i in range(4)]
        r['bays'].append(row)
with tempfile.TemporaryDirectory() as t:
    copy=Path(t)/'edition'
    shutil.copytree(edition,copy)
    pdf=copy/'last-market.pdf'
    for name in ['white_full','local_patch']:
        shutil.copyfile(edition/'last-market.pdf',pdf)
        with fitz.open(pdf) as d:
            pg=d[0]
            box=pg.rect if name=='white_full' else fitz.Rect(107,310,124,325)
            pg.draw_rect(box,fill=(1,1,1),color=(1,1,1),overlay=True)
            d.saveIncr()
        r[name]=verify(copy)
        assert r[name]['code']==2 and 'visible PDF page differs' in r[name]['stderr']
print(json.dumps(r,ensure_ascii=False,indent=2))
