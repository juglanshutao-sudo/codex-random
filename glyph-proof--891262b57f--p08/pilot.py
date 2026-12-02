"""Check the risky assumption first: equal shaping can receive new glyph IDs."""
from pathlib import Path
import hashlib
import json
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from shape import Shaper


def pilot():
    hb = Shaper()
    result = {'engine':hb.version,'text':'fi','fonts':{}}
    row = dict(text='fi',language='en',script='Latn',direction='ltr',features={'liga':1})
    for name in ('source','equivalent','lost-liga'):
        path=Path(__file__).parent/'examples'/(name+'.ttf')
        font = hb.open_font(path.read_bytes())
        try:
            stream = hb.run(font,row)
        finally:
            hb.destroy['font'](font)
        with TTFont(path) as tt:
            gs = tt.getGlyphSet()
            glyphs = []
            for gid, cluster, pos in stream:
                pen=DecomposingRecordingPen(gs)
                gs[tt.getGlyphName(gid)].draw(pen)
                dig=hashlib.sha256(repr(pen.value).encode()).hexdigest()
                glyphs.append(dict(gid=gid,cluster=cluster,position=pos,outline_sha256=dig))
            result['fonts'][name]=glyphs
    return result


if __name__=='__main__':
    print(json.dumps(pilot(),indent=2))
