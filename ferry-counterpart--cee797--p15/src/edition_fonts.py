"""Embed native, searchable Noto Chinese subsets in ReportLab's PDF text layer."""
from pathlib import Path
import os
import struct
from io import BytesIO
from fontTools import subset
from fontTools.ttLib import TTCollection, TTLibError, TTFont as OpenType
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

DEFAULT_DIRECTORY=Path('/usr/share/fonts/opentype/noto')
# Timestamps from the issued V3 font subsets (OpenType seconds since 1904).
# FontBuilder otherwise stamps a fresh time into the font on every run.
ISSUED_STAMPS={'Sans':3879138222,'Serif':3879138223}

def load_face(directory,style):
    filename=f'Noto{style}CJK-Regular.ttc'
    path=directory/filename
    expected=f'Noto{style}CJKsc-Regular'
    hint='请将 NOTO_CJK_DIR 指向同时包含 NotoSansCJK-Regular.ttc 和 NotoSerifCJK-Regular.ttc 的目录。'
    if not path.is_file():
        raise SystemExit(f'缺少字体文件 {path}。{hint}')
    try:
        with TTCollection(path,lazy=True) as collection:
            names=[font['name'].getDebugName(6) for font in collection.fonts]
        if expected not in names:
            found=', '.join(name or '(unnamed)' for name in names)
            raise SystemExit(f'{path} 中没有简体常规字体面 {expected}。已找到 {found}。{hint}')
        return OpenType(path,fontNumber=names.index(expected))
    except (OSError, TTLibError, struct.error, KeyError) as error:
        raise SystemExit(f'无法读取字体合集 {path}（所需字体面 {expected}）：{error}。{hint}') from None

def register():
    directory=Path(__file__).resolve().parent
    font_dir=Path(os.environ.get('NOTO_CJK_DIR') or DEFAULT_DIRECTORY).expanduser()
    corpus=''.join((directory/file).read_text() for file in ['build.py','scene.py'])
    corpus+=''.join(chr(i) for i in range(32,127))
    for style in ['Sans','Serif']:
        source=load_face(font_dir,style)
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
        font.font.recalcTimestamp=False
        font.font['head'].created=font.font['head'].modified=ISSUED_STAMPS[style]
        buf=BytesIO();font.save(buf);buf.seek(0)
        source.close()
        pdfmetrics.registerFont(TTFont(name,buf))
