"""Build a proof sheet from an exported brush. Optional dependency: Pillow."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
bundle = HERE/"evidence"/"headland"
rgb = Image.open(bundle/"color.ppm").convert("RGB")
mask = Image.open(bundle/"opaque.pbm").convert("L")
alpha = mask.point(lambda value: 255-value)
background = Image.new("RGB",rgb.size)
bg = ImageDraw.Draw(background)
for y in range(0,rgb.height,5):
    for x in range(0,rgb.width,5):
        fill=("#d4d8cf","#a9b5ad")[(x//5+y//5)%2]
        bg.rectangle((x,y,x+4,y+4),fill=fill)
composite = Image.composite(rgb,background,alpha)
sheet=Image.new("RGB",(1068,334),"#f1efe6")
d=ImageDraw.Draw(sheet)
def font(size):
    return ImageFont.load_default(size=size)
d.text((25,15),"Headland brush",fill="#172d3a",font=font(28))
d.text((26,52),"Indexed ILBM    /    81 x 46 pixels    /    3 bitplanes + stencil",fill="#3c535e",font=font(16))
for i,(name,im) in enumerate((("Stored palette RGB",rgb),("Opaque mask",mask),("Brush on checkerboard",composite))):
    x=26+i*344
    sheet.paste(im.resize((324,184),Image.Resampling.NEAREST).convert("RGB"),(x,90))
    d.text((x,286),name,fill="#172d3a",font=font(18))
sheet.save(HERE/"evidence"/"headland-proof.png")
