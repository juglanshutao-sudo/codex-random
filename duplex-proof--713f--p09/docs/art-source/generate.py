from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math
root=Path('examples/art')
regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def f(sz,weight=False): return ImageFont.truetype(bold if weight else regular,sz)
for back in [False, True]:
    w,h=372,504
    paper='#EDE7CF' if not back else '#20383F'
    fg='#20383F' if not back else '#F0E9D7'
    accent='#B95036' if not back else '#DCA856'
    im=Image.new('RGB',(w,h),paper);d=ImageDraw.Draw(im)
    d.rectangle((15,15,w-16,h-16),outline=fg,width=2)
    d.rectangle((25,26,34,54),fill=accent)
    d.text((44,28),'SURVEY LOG     07' if not back else 'RETURN MARK    07',font=f(15,True),fill=fg)
    if not back:
        for i in range(9):
            pts=[(x,335+i*6+5*math.sin(x*.035+i*.42)) for x in range(27,345)]
            d.line(pts,fill=fg,width=1)
        d.polygon([(68,341),(114,309),(171,297),(215,313),(298,343)],fill=fg)
        d.polygon([(150,300),(160,177),(193,177),(206,303)],fill=accent)
        d.polygon([(160,177),(171,165),(186,165),(195,177)],fill=fg)
        d.rectangle((165,139,188,165),outline=fg,width=4)
        d.polygon([(159,138),(177,119),(195,138)],fill=fg)
        d.line((176,119,176,102),fill=fg,width=2)
        name='Needle light'
    else:
        for r in [34,54,76,99,122]:
            d.ellipse((185-r,235-r,185+r,235+r),outline=fg,width=1)
        d.polygon([(119,293),(150,199),(264,148),(220,250)],fill=accent)
        d.polygon([(119,293),(186,223),(264,148),(220,250)],fill=fg)
        d.ellipse((176,212,196,232),fill=paper)
        name='East return'
    d.line((26,399,345,399),fill=fg,width=2)
    d.text((26,409),name,fill=fg,font=f(35,True))
    d.text((28,461),'TIDAL LIGHTHOUSE ARCHIVE',font=f(12),fill=fg)
    im.save(root/('return.jpg' if back else 'needle.png'),quality=93)
