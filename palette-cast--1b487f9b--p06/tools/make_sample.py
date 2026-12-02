"""Build an original TTF. All shapes, mappings and colors belong to this project."""
from pathlib import Path
from struct import pack
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.DefaultTable import DefaultTable

ROOT = Path(__file__).resolve().parents[1]
ORDER = [".notdef", "sound", "shoal", "beacon", "plate", "notch", "rivet", "flare", "mast", "lamp"]
SHAPES = {
    ".notdef": [[(85,50),(85,720),(630,720),(630,50)],[(140,105),(575,105),(575,665),(140,665)]],
    "plate": [[(65,320),(240,670),(490,670),(675,320),(490,100),(240,100)]],
    "notch": [[(80,340),(360,590),(650,340),(360,190)]],
    "rivet": [[(318,310),(318,420),(405,420),(405,310)]],
    "flare": [[(160,558),(280,585),(360,740),(432,584),(565,556),(410,516),(360,452),(312,520)]],
    "mast": [[(204,85),(330,570),(398,570),(547,85)]],
    "lamp": [[(197,540),(197,647),(345,736),(511,645),(511,540)]],
}
FALLBACK = {"sound":"plate","shoal":"notch","beacon":"mast"}
PALETTES = [(27,79,96,255),(221,150,58,204),(27,79,96,255),(100,125,125,255),(231,221,188,255),
            (149,202,234,220),(184,77,61,255),(80,96,134,255),(240,230,214,255)]
def polygon_glyph(contours):
    pen = TTGlyphPen(None)
    for points in contours:
        pen.moveTo(points[0])
        for p in points[1:]:
            pen.lineTo(p)
        pen.closePath()
    return pen.glyph()

def raw(font, tag, data):
    table = DefaultTable(tag)
    table.data = data
    font[tag] = table

def build():
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(ORDER)
    fb.setupCharacterMap({0xe700+i: n for i,n in enumerate(ORDER[1:4])})
    fb.setupGlyf({n:polygon_glyph(SHAPES[FALLBACK.get(n,n)]) for n in ORDER})
    fb.setupHorizontalMetrics({n:(750,min(p[0] for c in SHAPES[FALLBACK.get(n,n)] for p in c)) for n in ORDER})
    fb.setupHorizontalHeader(ascent=820,descent=-180)
    fb.setupNameTable({"familyName":"Palette Cast Soundings","styleName":"Regular","uniqueFontIdentifier":"PaletteCastSoundings-1.000",
                       "fullName":"Palette Cast Soundings","psName":"PaletteCastSoundings","version":"Version 1.000",
                       "licenseDescription":"MIT License; see LICENSE in the Palette Cast distribution."})
    fb.setupOS2(sTypoAscender=820,sTypoDescender=-180,usWinAscent=820,usWinDescent=180)
    fb.setupPost()
    fb.setupMaxp()
    font=fb.font
    font.recalcTimestamp=False
    font['head'].created=font['head'].modified=3800000000
    bases=[(1,0,3),(2,1,3),(3,4,2)]
    layers=[(4,0),(5,1),(6,65535),(7,2),(8,0),(9,1)]
    raw(font,'COLR',pack('>HHIIH',0,3,14,32,6)+b''.join(pack('>HHH',*b) for b in bases)+b''.join(pack('>HH',*l) for l in layers))
    labels=['Estuary','Night fog','Body','Lens','Spark','Reserve','Paper']
    for i,label in enumerate(labels,256):
        font['name'].setName(label,i,3,1,0x409)
    data=pack('>HHHHIHHIII',1,5,2,9,28,0,4,64,72,76)
    data+=b''.join(bytes((b,g,r,a)) for r,g,b,a in PALETTES)
    data+=pack('>II7H',1,2,*range(256,263))
    raw(font,'CPAL',data)
    font.save(ROOT/'samples'/'soundings.ttf')

if __name__=='__main__':
    build()
