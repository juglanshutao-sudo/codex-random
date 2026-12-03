"""Original procedural station scene. All sources use exact scanline runs."""
import math
from PIL import Image, ImageDraw, ImageFont
import deep

W,H = 224,128


def font(size, bold=False, mono=False):
    family = "DejaVuSansMono" if mono else "DejaVuSans"
    name = family + ("-Bold" if bold else "") + ".ttf"
    try:
        return ImageFont.truetype(name, size)
    except OSError:
        return ImageFont.load_default(size=size)


def surface(name,z,rgb):
    return dict(kind="surface",id=name,z=z,rgba=[*rgb,1])


def vol(name,z,back,tau,color):
    a=round(-math.expm1(-tau),9)
    return dict(kind="volume",id=name,z=z,back=back,rgba=[*(round(v*a,11) for v in color),a])


def linear_color(rgb):
    unit = [v/255 for v in rgb]
    return [round(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4,7) for v in unit]


def sources():
    # All drawing happens in source layers, before any depth operation.
    city = Image.new("RGB",(W,H))
    draw = ImageDraw.Draw(city)
    for y in range(H):
        k = min(y/79,1)
        rgb=tuple(round(a+k*(b-a)) for a,b in zip((12,18,42),(68,85,111)))
        draw.line((0,y,W,y),fill=rgb)
    draw.ellipse((161,15,181,35), fill=(171,203,213))
    for i in range(33):
        x=i*8-7
        top=49+(i*53)%27
        draw.rectangle((x,top,x+7,88),fill=(26+i%3*4,36+i%4*3,58+i%5*3))
        for j in range(3):
            if (i+j)%3:
                draw.line((x+2,top+4+j*5,x+3,top+4+j*5),fill=(119,125,130))
    draw.polygon([(0,87),(W,80),(W,H),(0,H)],fill=(21,29,39))
    for i in range(-9,11):
        draw.line((129+i,82,104+i*49,128),fill=(47,64,73))
    for y in (85,89,96,106,122):
        draw.line((0,y+6,W,y-8),fill=(49,65,73))
    sign = Image.new("RGB",(W,H))
    s=ImageDraw.Draw(sign)
    s.rectangle((68,63,70,91),fill=(104,111,110))
    s.rectangle((149,63,151,89),fill=(104,111,110))
    s.rounded_rectangle((53,36,163,67),radius=3,fill=(250,157,101))
    s.rounded_rectangle((55,38,161,65),radius=2,fill=(32,37,43))
    s.text((60,37),"EXIT",font=font(21,True),fill=(255,178,99),stroke_width=0)
    s.line((121,50,150,50),fill=(255,185,109),width=3)
    s.line([(144,44),(151,50),(144,56)],fill=(255,185,109),width=3)
    s.line((61,62,88,62),fill=(140,100,80))
    fence=Image.new("1",(W,H))
    f=ImageDraw.Draw(fence)
    for x in (-7,24,56,92,132,178,221):
        y=81+int((W-x)*.09)
        f.line((x,y,x,H),fill=1,width=3)
        f.ellipse((x-2,y-2,x+2,y+2),fill=1)
    f.line((0,101,W,80),fill=1,width=3)
    f.line((0,114,W,90),fill=1,width=2)
    arrays={key:[] for key in ("plate","mist","plume","sign","fence")}
    for y in range(H):
        for x in range(W):
            bg=linear_color(city.getpixel((x,y)))
            arrays["plate"].append([surface("station",15,bg)])
            # Moderate base haze; a second lit bank crosses it diagonally.
            density=round(.32+.42*math.exp(-((y-68)/30)**2),2)
            arrays["mist"].append([vol("mist",2,10,density,(.115,.27,.37))])
            center=72-16*math.sin((x-28)/87)
            lit=round(.95*math.exp(-((y-center)/17)**2)*math.exp(-((x-70)/138)**2),2)
            arrays["plume"].append([vol("plume",4,12,lit,(.38,.19,.105))] if lit>.02 else [])
            ink=sign.getpixel((x,y))
            arrays["sign"].append([surface("exit",6,linear_color(ink))] if any(ink) else [])
            arrays["fence"].append([surface("railing",3,(.007,.012,.022))] if fence.getpixel((x,y)) else [])
    return arrays


def create(out):
    for name,pixels in sources().items():
        deep.write(out/(name+".deep.json.gz"),W,H,pixels)
