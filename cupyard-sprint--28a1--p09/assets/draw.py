"""Generate the original injection-moulded cup and masthead illustration (Pillow)."""
from pathlib import Path
from math import sin,pi,exp,sqrt
from PIL import Image, ImageDraw
root=Path(__file__).parent
W,H=248,242
def cup():
    img=Image.new('RGBA',(W,H));d=ImageDraw.Draw(img)
    for y in range(26,213):
        t=(y-26)/187; rad=72+33*t
        if 170<y<178:rad+=2
        if y>197:rad+=3
        for x in range(int(124-rad),int(124+rad)+1):
            k=(x-124)/rad
            lam=.65+.27*sqrt(max(0,1-k*k))+.23*exp(-((k+.45)/.27)**2)-.18*exp(-((k-.7)/.19)**2)+.03*sin(8*k)
            if y>197:lam*=.96
            a=int(238*lam);b=int((77+24*(1-t))*lam);c=int((24+14*(1-t))*lam)
            img.putpixel((x,y),(min(255,a),min(255,b),min(255,c),255))
    d.ellipse((52,9,196,47),fill='#ad3014',outline='#d85529',width=2)
    d.ellipse((59,12,189,39),fill='#db4e21',outline='#fb9257',width=3)
    d.arc((52,9,196,45),8,177,fill='#ffab70',width=4)
    for x,y in [(95,24),(124,20),(153,25)]:
        d.ellipse((x-6,y-2,x+6,y+2),fill='#943514')
    for y,r in [(164,99),(174,100),(187,103)]:
        d.arc((124-r,y-17,124+r,y+13),0,180,fill='#b94317',width=3)
        d.arc((124-r,y-14,124+r,y+16),0,155,fill='#fe8549',width=2)
    d.ellipse((14,191,234,227),fill='#a83b19')
    d.ellipse((14,189,234,221),fill='#eb6833')
    d.arc((16,186,232,221),8,164,fill='#ff9960',width=3)
    d.arc((44,57,203,102),93,155,fill='#f98b56',width=2)
    for x in (91,110,129):
        d.polygon([(x,126),(x+15,104),(x+24,104),(x+9,126)],fill='#ffe4b5')
    return img
c=cup();c.save(root/'cup.png',optimize=True)
hero=Image.new('RGBA',(720,268)); d=ImageDraw.Draw(hero)
d.ellipse((43,174,671,249),outline='#bcbdb0',width=2)
d.arc((60,153,683,235),5,162,fill='#c5c6b6',width=2)
for x,y,l in [(135,70,69),(110,79,52),(511,68,66),(525,78,63),(494,89,55)]:
    d.line((x,y,x+l,y-13),fill='#98a29a',width=3)
for x,y,size,angle in [(217,106,134,0),(331,106,134,0),(280,4,134,-10),(458,86,108,18),(118,121,106,-20)]:
    obj=c.resize((size,round(size*H/W)),Image.Resampling.LANCZOS).rotate(angle,Image.Resampling.BICUBIC,expand=True)
    hero.alpha_composite(obj,(x,y))
hero.save(root/'masthead.png',optimize=True)
