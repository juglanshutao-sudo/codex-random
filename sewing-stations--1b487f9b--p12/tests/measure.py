"""Independent PDF-path checks. Does not import or run the layout or PDF source."""
from pathlib import Path
from sys import argv
import fitz
out=Path(argv[1]) if len(argv)>1 else Path(__file__).resolve().parents[1]/'evidence'
unit=72/25.4
for file,expected in [('five.pdf',[20,62.5,105,147.5,190]),('edited.pdf',[20,63,77,105,147.5,190]),('three-bands.pdf',[14,47,61,96,114,149,163,192])]:
    with fitz.open(out/file) as doc:
        page=doc[0]
        assert len(doc)==1
        W,H=page.rect.width/unit,page.rect.height/unit
        assert abs(W-297)<0.02 and abs(H-210)<0.02,(W,H)
        glyphs=[];rule=[]
        for path in page.get_drawings():
            for op in path['items']:
                if op[0]!='l': continue
                (x,y),(X,Y)=[tuple(v/unit for v in pt) for pt in op[1:3]]
                if abs(y-60.5)<.02 and abs(Y-65.5)<.02 and abs(X-x)<.02:glyphs.append(round(x-16,3))
                if abs(y-101)<.02 and abs(Y-101)<.02 and X-x>99:rule.append(round(X-x,3))
        assert glyphs==expected,(glyphs,expected)
        assert rule==[100.0],rule
        print(file,'media box',round(W,3),round(H,3),'mm; calibration',rule,'mm; holes',glyphs)
        if file=='three-bands.pdf':page.get_pixmap(matrix=fitz.Matrix(1.4,1.4)).save(out/'print-proof.png')
