"""Produce an original layered illustration and a deliberately stale reference."""
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_STORED
from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
SIZE = (480, 300)

def blank(size=SIZE):
    return Image.new("RGBA", size)

def png(image):
    buffer = BytesIO()
    image.save(buffer,"PNG")
    return buffer.getvalue()

def add(zipfile, name, data):
    member = ZipInfo(name, (2026,12,1,0,0,0))
    member.compress_type = ZIP_STORED
    zipfile.writestr(member,data)

def layers():
    sky=blank()
    ink=ImageDraw.Draw(sky)
    for y in range(300):
        t=y/299
        ink.line((0,y,479,y),fill=tuple(round(a+(b-a)*t) for a,b in zip((39,61,98),(254,180,119)))+(255,))
    ink.ellipse((74,76,170,172), fill="#FFD696")
    for x,y in [(262,30),(302,57),(32,55),(421,42),(218,75),(373,73)]:
        ink.line((x-2,y,x+2,y),fill="#FBE4BB")
        ink.line((x,y-2,x,y+2),fill="#FBE4BB")
    sea=blank()
    ink=ImageDraw.Draw(sea)
    ink.polygon([(-8,183),(74,151),(136,164),(187,144),(210,155),(263,135),(306,147),(345,149),(410,137),(480,151),(480,301),(-8,301)],fill="#655F84")
    ink.rectangle((0,178,479,299),fill="#36586D")
    for row in range(20):
        start=(row*37)%67
        y=180+row*6
        for x in range(start-57,490,89):
            ink.line((x,y,x+17+row%4*7,y),fill="#648193",width=1)
    headland=blank()
    ink=ImageDraw.Draw(headland)
    ink.polygon([(0,279),(46,255),(79,262),(136,242),(178,255),(260,287),(298,300),(0,300)],fill="#202E45")
    ink.polygon([(288,211),(309,191),(336,184),(352,159),(393,163),(420,188),(480,179),(480,300),(378,300),(337,254)],fill="#283947")
    tower=blank((60,100))
    ink=ImageDraw.Draw(tower)
    ink.polygon([(18,28),(41,28),(48,94),(10,94)],fill="#F8D6A6")
    ink.polygon([(16,56),(43,56),(45,69),(14,69)],fill="#B6514B")
    ink.rectangle((16,20,42,28),fill="#30414F")
    ink.rectangle((18,10,40,21),fill="#E8AC68")
    ink.polygon([(13,11),(28,0),(44,11)],fill="#384053")
    ink.rectangle((25,81,31,94),fill="#465366")
    for x in (19,29,39): ink.line((x,12,x,20),fill="#5F595D",width=2)
    beacon=blank((15,15))
    ink=ImageDraw.Draw(beacon)
    ink.ellipse((3,3,11,11),fill="#FFF4C3")
    ink.line((0,7,14,7),fill="#FFF4C3")
    ink.line((7,0,7,14),fill="#FFF4C3")
    guide=Image.new("RGBA",SIZE,"#F31FAB")
    return dict(sky=sky, sea=sea, headland=headland, tower=tower, beacon=beacon, guide=guide)

def write(path, drift):
    art=layers()
    # The reference places the lantern at its original painting coordinates.
    merged=art["sky"].copy()
    for name,xy in [("sea",(0,0)),("headland",(0,0)),("tower",(334,74)),("beacon",(356,82))]:
        merged.alpha_composite(art[name],xy)
    root=ET.Element("image",w="480",h="300",version="0.0.6", name="Harbor at first light")
    top=ET.SubElement(root,"stack")
    def layer(stack,name,xy=(0,0),**attrs):
        ET.SubElement(stack,"layer",src=f"data/{name}.png",name=name,x=str(xy[0]),y=str(xy[1]),**attrs)
    layer(top,"guide",visibility="hidden")
    shore=ET.SubElement(top,"stack",name="Headland",isolation="isolate")
    lamp=ET.SubElement(shore,"stack",name="Lighthouse",isolation="isolate")
    layer(lamp,"beacon",(356+drift,82))
    layer(lamp,"tower",(334,74))
    layer(shore,"headland")
    layer(top,"sea")
    layer(top,"sky")
    thumb=merged.copy()
    thumb.thumbnail((256,256),Image.Resampling.LANCZOS)
    with ZipFile(path,"w") as z:
        add(z,"mimetype",b"image/openraster")
        add(z,"stack.xml",ET.tostring(root,encoding="utf-8",xml_declaration=True))
        for name,image in art.items(): add(z,f"data/{name}.png",png(image))
        add(z,"mergedimage.png",png(merged))
        add(z,"Thumbnails/thumbnail.png",png(thumb))

if __name__=="__main__":
    write(ROOT/"harbor.ora",0)
    write(ROOT/"harbor-shift.ora",16)
