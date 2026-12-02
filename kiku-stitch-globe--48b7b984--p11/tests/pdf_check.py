"""Read the produced file, checking actual PDF drawing coordinates in physical units."""
import json, sys
from pathlib import Path
import fitz

doc=fitz.open(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'examples'/'cinnabar-atlas.pdf')
unit=25.4/72
lines=[]
for path in doc[0].get_drawings():
    for op in path['items']:
        if op[0]=='l':
            a,b=op[1:3]
            if abs(a.y-b.y)<.002 and abs(a.x*unit-18)<.001:
                lines.append([round(a.y*unit,3),round(abs(a.x-b.x)*unit,3)])
for y,n in [(88,100),(117,60),(145,60),(181,30)]:assert [y,n] in lines,(y,n)
assert len(doc)==17
for i in range(128):
    card=doc[i//8+1].get_text()
    assert ('STITCH '+str(i+1)+'\n') in card
print(json.dumps({'A4mm':[round(x*unit,2) for x in doc[0].rect.br],'pages':len(doc),'stepLabels':128,'horizontalLinesAtYmmAndLengthMM':lines},indent=2))
