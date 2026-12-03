"""Rebuild the small outline vocabulary for self-contained Chinese print labels.

Usage: python tools/print_glyphs.py /path/to/NotoSansCJK-Regular.ttc
"""
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from pathlib import Path
import sys,json
font=TTFont(sys.argv[1],fontNumber=2)
glyphs=font.getGlyphSet()
cmap=font.getBestCmap()
vocabulary='书头尾实寸刺孔样板沿外框裁下按虚线对折同一端齐逐帖转印拼接将相邻纸条的上下两个十字重合再固定校准用直尺量取两端刻度间距应为毫米'
class PDFPen(BasePen):
    def __init__(self):super().__init__(glyphs);self.commands=[]
    def emit(self,op,*points):self.commands.append(' '.join([str(int(round(x))) for pt in points for x in pt]+[op]))
    def _moveTo(self,p):self.emit('m',p)
    def _lineTo(self,p):self.emit('l',p)
    def _curveToOne(self,p,q,r):self.emit('c',p,q,r)
    def _closePath(self):self.emit('h')
    def _endPath(self):pass
mapping={}
for char in sorted(set(vocabulary)):
    pen=PDFPen();glyphs[cmap[ord(char)]].draw(pen);mapping[char]=' '.join(pen.commands)
Path(__file__).resolve().parents[1].joinpath('print-glyphs.js').write_text('// Noto Sans CJK SC outlines, SIL OFL 1.1. See FONT-LICENSE.txt.\nconst PRINT_GLYPHS='+json.dumps(mapping,ensure_ascii=False,separators=(',',':'))+';\n')
