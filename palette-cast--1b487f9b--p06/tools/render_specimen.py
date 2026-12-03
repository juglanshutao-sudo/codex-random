"""Render the test glyphs with FreeType through Pillow, using both CPAL palettes."""
import io
from pathlib import Path
import struct
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
def render():
    data=(ROOT/'samples/soundings.ttf').read_bytes()
    n,=struct.unpack_from('>H',data,4)
    cpal=next(off for tag,_,off,_ in (struct.unpack_from('>4sIII',data,12+16*i) for i in range(n)) if tag==b'CPAL')
    im=Image.new('RGB',(710,412),'#F5F2EA')
    draw=ImageDraw.Draw(im)
    title=ImageFont.load_default(size=27)
    label=ImageFont.load_default(size=16)
    draw.text((26,16),'Soundings / palette proof',font=title,fill='#273E43')
    for x,word in zip([202,373,544],['sound','shoal','beacon']):
        draw.text((x,57),word,font=label,fill='#273E43')
    for i,(bg,fg,name) in enumerate([('#FAF6EB','#483A35','Estuary'),('#27334B','#F2E1B5','Night fog')]):
        y=87+151*i
        draw.rectangle((14,y,695,y+138),fill=bg)
        draw.text((27,y+41),f'P{i}',font=title,fill=fg)
        draw.text((27,y+78),name,font=label,fill=fg)
        variant=bytearray(data)
        struct.pack_into('>H',variant,cpal+12,(0,4)[i])
        font=ImageFont.truetype(io.BytesIO(variant),size=144)
        for j,x in enumerate([175,346,517]):
            draw.text((x,y+121),chr(0xe700+j),font=font,anchor='ls',fill=fg,embedded_color=True)
    im.save(ROOT/'evidence/specimen.png')
if __name__=='__main__':
    render()
