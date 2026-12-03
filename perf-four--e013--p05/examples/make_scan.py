"""Original 300 dpi calibration coupon. Describes geometry in physical units."""
import math
from pathlib import Path
from PIL import Image, ImageDraw


def specimen(horizontal=10.5, vertical=11, *, missing=False, opposite=None, dpi=300):
    scale = 3
    w,h = 420,365
    l,r,t,b = 34,386,31,334
    image = Image.new("RGB",(w*scale,h*scale),"#172526")
    pen=ImageDraw.Draw(image)
    def rect(points,fill):
        pen.rectangle(tuple(n*scale for n in points),fill=fill)
    rect((l,t,r,b),"#e6d9b6")
    def notches(start,end,fixed,gauge,axis,skip):
        if gauge is None:
            return
        step=20/25.4*dpi/gauge
        for k in range(int((end-start)/step)):
            if k in skip:
                continue
            pos = start + (k+.54)*step
            x,y = (pos,fixed) if axis=="x" else (fixed,pos)
            radius = step*.30
            pen.ellipse(tuple(round(n*scale) for n in (x-radius,y-radius,x+radius,y+radius)),fill="#172526")
    notches(l,r,t,horizontal,'x',{5,10} if missing else set())
    notches(l,r,b,opposite if opposite else horizontal,'x',set())
    notches(t,b,l,vertical,'y',set())
    notches(t,b,r,vertical,'y',set())
    rect((l+17,t+17,r-17,b-17),"#345953")
    rect((l+20,t+20,r-20,b-20),"#e6d9b6")
    pen.text((58*scale,73*scale),'20 mm',fill='#345953',font_size=27*scale)
    pen.text((58*scale,112*scale),'PERFORATION STUDY',fill='#345953',font_size=15*scale)
    pen.text((58*scale,207*scale),'Calibration specimen',fill='#345953',font_size=14*scale)
    pen.text((58*scale,231*scale),'Number 05',fill='#345953',font_size=13*scale)
    for k in range(21):
        x=(58+k*dpi/25.4)*scale
        pen.line((x,171*scale,x,(157 if k%5==0 else 164)*scale),fill='#345953',width=scale)
    return image.resize((w,h),Image.Resampling.LANCZOS)


if __name__=='__main__':
    specimen(missing=True).save(Path(__file__).with_name('compound.png'),dpi=(300,300))
