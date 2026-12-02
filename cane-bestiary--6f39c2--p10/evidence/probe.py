"""Bounded V0 reduction trial; requires Pillow. Output path optional."""
import sys
from PIL import Image, ImageDraw
from math import hypot
from pathlib import Path

def trial(radius, eye):
    im = Image.new("RGB", (2*radius+1,)*2, "#10272e")
    for py in range(im.height):
        for px in range(im.width):
            x,y=(px-radius)/radius,(py-radius)/radius
            if hypot(x,y) > .98: continue
            color="#bc815a"
            if hypot(x/.76,(y-.06)/.76)<1: color="#ede1b8"
            if abs(abs(x)-.42)<max(0, (.05-y)/2) and -.69<y<-.15: color="#e3b75b"
            for cx in [-.31,.31]:
                if hypot((x-cx)/eye,(y+.06)/eye)<=1: color="#188480"
                if hypot((x-cx)/eye,(y+.06)/eye)<=.38: color="#132832"
            im.putpixel((px,py),tuple(bytes.fromhex(color[1:])))
    return im
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("reduction.png")
    sheet=Image.new("RGB",(302,126),"#10272e")
    for n,r in enumerate((12,24,48)):
        for row,eye in enumerate((.08,.18)):
            im=trial(r,eye)
            pixels=list(im.getdata())
            pupil=pixels.count((19,40,50))
            horn=pixels.count((227,183,91))
            print(f"r={r} eye={eye} pupil_px={pupil} horn_px={horn}")
            if eye==.18 and r>=24: assert pupil>=12 and horn>=60
            if r==12 and eye==.08: assert pupil<4
            sheet.paste(im.resize((50,50),Image.Resampling.NEAREST),(n*100+22,row*62+6))
    sheet.save(out)
