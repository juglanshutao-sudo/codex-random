"""Generate the original teaching print, using only Pillow shapes and fonts."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

def make():
    w,h=1009,727
    im=Image.new("RGB",(w,h),"#f6ead4")
    d=ImageDraw.Draw(im)
    ink="#153e38"
    rust="#cf502c"
    for x in range(0,w,38):
        for y in range(0,h,38):
            if (x//38+y//38)%2:
                d.rectangle((x,y,x+37,y+37),fill="#ede3cd")
    for y in range(145,586,44):
        pts=[]
        for x in range(-5,w+5,4):
            bend=24*math.sin(x/92+y/75)+71*math.exp(-((x-605)/155)**2)*math.sin(y/152)
            pts.append((x,round(y+bend)))
        d.line(pts,fill=ink,width=6)
    d.ellipse((730,84,822,176),fill=rust)
    d.polygon([(123,555),(235,492),(199,565),(230,592)],fill=rust)
    d.rectangle((0,0,w,87),fill=ink)
    d.text((32,18),"WAVE FIELD",font=ImageFont.load_default(size=43), fill="#faf1dc")
    d.text((740,35),"CLASSROOM PLATE   A",font=ImageFont.load_default(size=19),fill="#faf1dc")
    d.rectangle((0,637,w,h),fill=ink)
    d.text((30,660),"01    WAVEFRONTS",font=ImageFont.load_default(size=30),fill="#faf1dc")
    for i in range(10):
        d.rectangle((705+i*25,680,730+i*25,692),fill=["#faf1dc",rust][i%2])
    return im

if __name__=="__main__":
    make().save(Path(__file__).with_name("wave-field.png"))
