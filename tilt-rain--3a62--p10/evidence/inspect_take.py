"""Build the listening score and print per-movement measurements from the FLAC."""
from pathlib import Path
import subprocess
import json

import numpy as np
from PIL import Image, ImageFont, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
score = json.loads((ROOT/'score.json').read_text())
e = np.loadtxt(ROOT/'demo/contacts.tsv', skiprows=2)
raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(ROOT/'demo/suite.flac'),'-f','s16le','-'])
pcm = np.frombuffer(raw, dtype='<i2').reshape(-1,2)/32768
print('movement | contacts | events/s | RMS L / R (dBFS)')
for a,b in [(0,18),(18,37),(37,57)]:
    n = np.sum((e[:,0]>=a*44100)&(e[:,0]<b*44100))
    dbfs = 10*np.log10(np.mean(pcm[a*44100:b*44100]**2,axis=0))
    print(f'{a}–{b} s | {n} | {n/(b-a):.2f} | {dbfs[0]:.1f} / {dbfs[1]:.1f}')
print('L/R correlation:', round(np.corrcoef(pcm.T)[0,1],4))
font_dir = Path('/usr/share/fonts/truetype/dejavu')
def font(size, bold=False):
    return ImageFont.truetype(str(font_dir/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')), size)
im = Image.new('RGB',(1220,540),'#f3efe3')
d = ImageDraw.Draw(im)
ink, clay, green, guide = '#262d28','#a1452c','#2a6458','#cbc6ba'
def label(x,y,s,size=16,color=ink,bold=False):
    d.text((x,y),s,font=font(size,bold),fill=color)
X = lambda sec: 96 + sec/57*1070
label(36,25,'What the Hand Leaves',40,bold=True)
label(800,45,'RAINSTICK     /     LISTENING SCORE',17,green,True)
for t,title in [(0,'I   Sounding'),(18,'II   Before it lands'),(37,'III   A narrow return')]:
    x=X(t)
    label(x,111,title,19,bold=True)
    d.line((x,143,x,434),fill=guide,width=1)
for tick in [0,5,10,15,20,25,30,35,40,45,50,55]:
    x=X(tick)
    d.line((x,434,x,441),fill=ink)
    label(x-4,443,f'{tick}',13)
label(1169,443,'s',13)
for y,text in [(162,'+90°'),(224,'0°'),(288,'−90°')]:
    label(34,y-10,text,14)
    d.line((96,y,1166,y), fill=guide)
d.line([(X(t),224-a*64/90) for t,a in score['gesture']],fill=clay,width=3)
label(37,333,'R cap',14)
label(37,410,'L cap',14)
for sample, grain, station, direction, amp in e:
    x=X(sample/44100); y=416-station/16*78
    d.line((x,y-1,x+1,y+1),fill=green if direction>0 else clay)
d.line((96,432,1166,432),fill=ink)
label(96,486,'Line   /   angle of tilt',16,clay,True)
label(395,486,'Marks   /   where each grain struck',16,ink,True)
label(850,486,'green → R cap      rust → L cap',15,green)
im.save(ROOT/'demo/listening-score.png')
