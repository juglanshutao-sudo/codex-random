"""Original deterministic two-ink landscape and board-paper textures."""
from pathlib import Path
from PIL import Image,ImageDraw
from math import sin,cos
import random
dst=Path(__file__).parent
rng=random.Random(2921)
w,h=1152,315
im=Image.new('RGB',(w,h),'#263f36')
d=ImageDraw.Draw(im)
# The sun is still behind the mountain. Engraving strokes cut across the ink.
d.ellipse((730,1,902,173),fill='#daa764')
for i in range(940):
 x=rng.randrange(w); y=rng.randrange(155)
 if im.getpixel((x,y))==(218,167,100):color='#bb8e59'
 else:color=rng.choice(['#3a5347','#425a4d','#455d50'])
 d.line((x,y,x+rng.randrange(3,41),y-1),fill=color)
for y in range(6,165,7):
 d.arc((715,-11,916,185),5,190,fill='#d0a066')
def ridge(ybase,xscale,amp,color,strokes):
 pts=[(x,int(ybase+amp*(sin(x/xscale)+.43*sin(x/54)+.25*sin(x/24)))) for x in range(-5,w+8,4)]
 d.polygon(pts+[(w,h),(0,h)],fill=color)
 for x,y in pts[::2]:
  d.line((x,y+4,x-12,y+12),fill=strokes,width=1)
ridge(121,131,36,'#617569','#819081')
ridge(158,83,27,'#415b4d','#69806d')
def pine(x,y,size,color,fleck):
 d.polygon([(x,y-size),(x-2,y),(x+2,y)],fill=color)
 for j in range(1,10):
  yy=y-size+size*j/11
  bw=size*(.045+.16*j/10)*rng.uniform(.8,1.12)
  d.polygon([(x,yy-size*.16),(x-bw,yy+size*.17),(x-2,yy+size*.11),(x+bw,yy+size*.19)],fill=color)
  if size>52:d.line((x-1,yy,x-bw+4,yy+size*.135),fill=fleck,width=1)
for layer,col,stroke in [(0,'#344f40','#65755b'),(1,'#1b372e','#48634e'),(2,'#142c25','#334f3f')]:
 baseline=194+layer*43
 for x in range(-5,w+30,8+layer*8):
  y=baseline+int(24*sin(x/103+layer))
  pine(x+rng.randrange(8),y,rng.randrange(24,56)+layer*14,col,stroke)
 ridge(baseline-1,102,15,col,stroke)
for _ in range(25000):
 x,y=rng.randrange(w),rng.randrange(h)
 a=im.getpixel((x,y));v=rng.choice([-11,-6,8,16]);d.point((x,y),fill=tuple(max(0,min(255,c+v)) for c in a))
im.save(dst/'woodcut.webp',quality=89)
