"""Original 300 DPI, sRGB two-ink editorial plate exercise; procedural contours."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from ink import RGB_PROFILE

img=Image.new('RGB',(580,690),'#f4eee8')
d=ImageDraw.Draw(img)
ink='#333366'
mono='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
serif='/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
def txt(x,y,s,font,size,fill=ink):
    d.text((x,y),s,font=ImageFont.truetype(font,size),fill=fill)
txt(30,22,'HYDROGRAPHIC STUDIES',mono,13)
txt(424,22,'PLATE  06',mono,13)
d.line((30,47,550,47),fill=ink)
txt(27,50,'Soundings',serif,73)
txt(32,140,'TIDAL BASIN   /   SECTION A',mono,13)
txt(436,140,'1 : 2400',mono,13)
xx,yy=np.meshgrid(np.arange(520),np.arange(384))
u=(xx-258)/247;v=(yy-196)/175
height=(.96*np.exp(-((u+.29)**2/.42+(v+.12+.23*np.sin(3*u))**2/.66))+
        .73*np.exp(-((u-.68)**2/.17+(v+.3-.18*u)**2/.6))+
        .24*np.exp(-((u+.95)**2/.15+(v-.67)**2/.33))+
        .055*np.sin(6*u+2*v)+.03*np.cos(8*v-1.7*u))
inks=np.array([[234,223,240],[213,211,232],[180,201,226],[144,186,216],[98,171,212],
               [76,143,201],[88,117,190],[104,92,174],[137,75,159],[170,65,143],[192,73,137]])
lev=np.floor(np.clip(height,0,1.099)*10).astype(int)
field=inks[lev].copy()
coast=(np.mod(height*20,1)<.065)&(height>.02)
field[coast]=[87,89,153]
img.paste(Image.fromarray(field.astype('uint8')),(30,174))
d.rectangle((30,174,549,557),outline=ink)
for x,y,label in [(113,403,'B.1'),(362,305,'B.2'),(480,440,'B.3')]:
    d.ellipse((x-7,y-7,x+7,y+7),fill='#87fa32',outline=ink,width=2)
    d.rectangle((x+12,y-9,x+44,y+8),fill='#f4eee8')
    txt(x+15,y-8,label,mono,11)
txt(30,577,'RELATIVE DEPTH',mono,12)
for i,col in enumerate(inks):
    x=32+i*23
    d.rectangle((x,602,x+22,619),fill=tuple(col))
txt(31,626,'SHOAL',mono,10)
txt(243,626,'DEEP',mono,10)
txt(336,577,'BUOY SIGNAL',mono,12)
d.ellipse((337,604,350,617),fill='#87fa32',outline=ink,width=1)
txt(357,602,'Gamut check',mono,12)
d.line((30,650,550,650),fill=ink)
txt(30,660,'BASIN ATLAS    /    TWO-INK PRINT STUDY',mono,11)
img.save(ROOT/'examples/demo/soundings.png',dpi=(300,300),icc_profile=RGB_PROFILE)
