"""Embed native, searchable Noto Chinese subsets in ReportLab's PDF text layer."""
from pathlib import Path
from io import BytesIO
from fontTools import subset
from fontTools.ttLib import TTFont as OpenType
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def register():
    directory=Path(__file__).resolve().parent
    corpus=''.join((directory/file).read_text() for file in ['build.py','scene.py'])
    corpus+=''.join(chr(i) for i in range(32,127))
    for style in ['Sans','Serif']:
        source=OpenType(f'/usr/share/fonts/opentype/noto/Noto{style}CJK-Regular.ttc',fontNumber=2)
        reduced=subset.Subsetter();reduced.populate(text=corpus);reduced.subset(source)
        order=source.getGlyphOrder();glyphset=source.getGlyphSet()
        glyphs={}
        for name in order:
            pen=TTGlyphPen(None)
            glyphset[name].draw(Cu2QuPen(pen,1,reverse_direction=True))
            glyphs[name]=pen.glyph()
        font=FontBuilder(source['head'].unitsPerEm,isTTF=True)
        font.setupGlyphOrder(order);font.setupCharacterMap(source.getBestCmap())
        font.setupGlyf(glyphs);font.setupHorizontalMetrics(source['hmtx'].metrics)
        font.setupHorizontalHeader(ascent=source['hhea'].ascent,descent=source['hhea'].descent)
        family='Ferry Workshop '+style
        name='FerryWorkshop'+style
        font.setupNameTable(dict(familyName=family,styleName='Regular',uniqueFontIdentifier=name,fullName=family,psName=name,version='Version 1.0',
            copyright=source['name'].getDebugName(0) or 'See the included Noto CJK copyright and license.'))
        font.setupOS2(sTypoAscender=source['OS/2'].sTypoAscender,sTypoDescender=source['OS/2'].sTypoDescender,usWinAscent=source['OS/2'].usWinAscent,usWinDescent=source['OS/2'].usWinDescent)
        font.setupPost();font.setupMaxp()
        buf=BytesIO();font.save(buf);buf.seek(0)
        pdfmetrics.registerFont(TTFont(name,buf))
